import encodings
from io import BytesIO
import hashlib
import logging
import re
import struct
import sys
import tracemalloc
import warnings
import openpyxl
from openpyxl.chart import BarChart,Reference
from openpyxl.packaging import custom as custom_properties
from zipfile import ZipFile,ZIP_BZIP2,ZIP_DEFLATED,ZIP_LZMA
from zlib import crc32
import pytest
from src.app.server import create_app
import src.app.workbook_view as view
from src.app.workbook_view import read_workbook_summary,INVALID_FILE,OVER_LIMIT,TOO_LARGE,MAX_ROWS,MAX_COLUMNS


def workbook_bytes(formula=False):
    wb=openpyxl.Workbook();wb.remove(wb.active)
    for name in ['1_TIN_NHAN_GOC','2_CHAM_CONG','3_TONG_KET','4_CAN_KIEM_TRA','5_CTV']:wb.create_sheet(name)
    detail=wb['2_CHAM_CONG'];detail.cell(5,1,'EVT01');detail.cell(5,6,'Nhân viên Demo')
    summary=wb['3_TONG_KET'];summary.cell(5,1,'Nhân viên Demo');summary.cell(5,9,'=60+60' if formula else 120);summary.cell(5,14,.5)
    ctv=wb['5_CTV'];ctv.cell(5,1,'EVT02');ctv.cell(5,2,'CTV Demo');ctv.cell(8,1,'TỔNG THEO NGƯỜI');ctv.cell(9,1,'CTV-1');ctv.cell(9,2,'CTV Demo');ctv.cell(9,3,30);ctv.cell(9,4,0)
    wb['4_CAN_KIEM_TRA'].cell(5,6,'Cần kiểm tra (chưa tính công)')
    stream=BytesIO();wb.save(stream);wb.close();return stream.getvalue()


SHEETS=['1_TIN_NHAN_GOC','2_CHAM_CONG','3_TONG_KET','4_CAN_KIEM_TRA','5_CTV']
EXPECTED=[('Nhân viên Demo','official',120,.5),('CTV Demo','contractor',30,0)]
def people(value):return [(p['name'],p['classification'],p['ot'],p['leave']) for p in value['people']]
def summary(content):return read_workbook_summary(content,'chamcong.xlsx')


def refused(content):
    with pytest.raises(ValueError) as caught:summary(content)
    return str(caught.value)


def saved(wb):
    stream=BytesIO();wb.save(stream);wb.close();return stream.getvalue()


def rewritten(content,change,extra=()):
    # A copy of the .xlsx with every part passed through change(name, bytes), then the (name, bytes) in extra.
    stream=BytesIO()
    with ZipFile(BytesIO(content)) as source,ZipFile(stream,'w',ZIP_DEFLATED) as target:
        for item in source.infolist():target.writestr(item.filename,change(item.filename,source.read(item.filename)))
        for name,data in extra:target.writestr(name,data)
    return stream.getvalue()


def with_parts_added(*parts):
    # The test workbook with more (name, bytes) parts in its archive.
    return rewritten(workbook_bytes(),lambda name,data:data,parts)


def parts_in_total(count):
    # The test workbook with empty parts added until its archive holds count parts.
    with ZipFile(BytesIO(workbook_bytes())) as archive:held=len(archive.namelist())
    return with_parts_added(*[(f'customXml/pad{index}.bin',b'') for index in range(count-held)])


def with_padding(size,content=None,byte=b'\0'):
    # content (by default the test workbook) with one more part of size bytes, all of them byte (zeros unless
    # given); deflated, it takes a small fraction of that.
    stream=BytesIO()
    with ZipFile(BytesIO(content or workbook_bytes())) as source,ZipFile(stream,'w',ZIP_DEFLATED,compresslevel=1) as target:
        for item in source.infolist():target.writestr(item.filename,source.read(item.filename))
        with target.open('customXml/item1.bin','w') as part:
            for start in range(0,size,1<<20):part.write(byte*min(1<<20,size-start))
    return stream.getvalue()


def compressed_with(member,compress_type):
    # The test workbook with member compressed in a way zipfile reads but Excel never writes. A Python built
    # without the module of that compression cannot write it, so the case is skipped there.
    module={ZIP_BZIP2:'bz2',ZIP_LZMA:'lzma'}.get(compress_type)
    if module:pytest.importorskip(module)
    stream=BytesIO()
    with ZipFile(BytesIO(workbook_bytes())) as source,ZipFile(stream,'w',ZIP_DEFLATED) as target:
        for item in source.infolist():
            target.writestr(item.filename,source.read(item.filename),
                            compress_type=compress_type if item.filename==member else ZIP_DEFLATED)
    return stream.getvalue()


def sheet_part(content,name):
    # The zip member holding the sheet called name, as the workbook and its relationships say.
    with ZipFile(BytesIO(content)) as archive:
        book=archive.read('xl/workbook.xml').decode();links=archive.read('xl/_rels/workbook.xml.rels').decode()
    [entry]=[e for e in re.findall(r'<sheet\b[^>]*>',book) if f'name="{name}"' in e]
    key='Id="%s"'%re.search(r'\br:id="([^"]+)"',entry)[1]
    [link]=[e for e in re.findall(r'<Relationship\b[^>]*>',links) if key in e]
    target=re.search(r'\bTarget="([^"]+)"',link)[1]
    return target[1:] if target.startswith('/') else 'xl/'+target


def with_part(member,edit,content=None):
    # content (by default the test workbook) with one zip member passed through edit(bytes).
    content=content or workbook_bytes()
    with ZipFile(BytesIO(content)) as archive:assert member in archive.namelist()
    return rewritten(content,lambda name,data:edit(data) if name==member else data)


def with_sheet(name,edit,content=None):
    content=content or workbook_bytes()
    return with_part(sheet_part(content,name),edit,content)


def replaced(data,old,new):
    # data with its first old replaced by new.
    assert old in data;return data.replace(old,new,1)


def with_doctype(member,doctype,content=None):
    # content (by default the test workbook) with doctype put in front of member's root element.
    def edit(data):
        text=data.decode();start=re.search(r'<[A-Za-z]',text).start()
        return (text[:start]+doctype+text[start:]).encode()
    return with_part(member,edit,content)


def with_declaration(declaration,codec='utf-8',bom=b'',member='[Content_Types].xml',sheet=None):
    # The test workbook with member (or the sheet called sheet) opening with declaration in place of any XML
    # declaration it had, written in codec after bom.
    def edit(data):
        if data.startswith(b'<?xml'):data=data[data.index(b'?>')+2:]
        return bom+(declaration+data.decode()).encode(codec)
    return with_sheet(sheet,edit) if sheet else with_part(member,edit)


EXCEL_DECLARATION='<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\r\n'  # openpyxl writes none
def declaring(encoding,**options):return with_declaration('<?xml version="1.0" encoding="%s"?>'%encoding,**options)


def declared_in_front(declaration):
    # An edit putting the bytes declaration in place of any XML declaration a part opens with.
    def edit(data):
        if data.startswith(b'<?xml'):data=data[data.index(b'?>')+2:]
        return declaration+data
    return edit


def utf16_declaring_a_lone_surrogate(data):
    # The part in UTF-16 after a byte order mark, its declaration holding half of a surrogate pair, which no UTF-16
    # text holds on its own.
    if data.startswith(b'<?xml'):data=data[data.index(b'?>')+2:]
    return b'\xff\xfe'+('<?xml version="1.0\ud800" encoding="UTF-16"?>'+data.decode()).encode('utf-16-le','surrogatepass')


def with_declared_size(declared,name=None):
    # Every sheet (or only the sheet called name) with its <dimension> replaced by declared.
    content=workbook_bytes();parts={sheet_part(content,n) for n in ([name] if name else SHEETS)}
    def change(member,data):
        if member not in parts:return data
        data,count=re.subn(rb'<dimension[^>]*/>',declared,data);assert count==1
        return data
    return rewritten(content,change)


ROWS_HELD={'2_CHAM_CONG':5,'3_TONG_KET':5,'4_CAN_KIEM_TRA':5,'5_CTV':9}
def streamed_workbook(extra_rows=None,extra_columns=0):
    # openpyxl's write-only mode is a real producer of sheets that declare no size.
    # extra_rows maps a sheet name to blank rows written after its content (ROWS_HELD rows).
    wb=openpyxl.Workbook(write_only=True);sheets={name:wb.create_sheet(name) for name in SHEETS}
    def blank(name,count):
        for _ in range(count):sheets[name].append([None])
    blank('2_CHAM_CONG',4);sheets['2_CHAM_CONG'].append(['EVT01',None,None,None,None,'Nhân viên Demo'])
    blank('3_TONG_KET',4);sheets['3_TONG_KET'].append(['Nhân viên Demo']+[None]*7+[120]+[None]*4+[.5]+[1]*extra_columns)
    blank('5_CTV',4);sheets['5_CTV'].append(['EVT02','CTV Demo']);blank('5_CTV',2)
    sheets['5_CTV'].append(['TỔNG THEO NGƯỜI']);sheets['5_CTV'].append(['CTV-1','CTV Demo',30,0])
    blank('4_CAN_KIEM_TRA',4);sheets['4_CAN_KIEM_TRA'].append([None]*5+['Cần kiểm tra (chưa tính công)'])
    for name,count in (extra_rows or {}).items():blank(name,count)
    return saved(wb)


def chart_sheet_workbook(name,with_chart):
    # Without a chart openpyxl cannot open the file at all; with one it opens, and the sheet has no rows.
    wb=openpyxl.load_workbook(BytesIO(workbook_bytes()));chart=BarChart()
    chart.add_data(Reference(wb['3_TONG_KET'],min_col=9,min_row=5,max_row=5))
    del wb[name];sheet=wb.create_chartsheet(name)
    if with_chart:sheet.add_chart(chart)
    return saved(wb)


def with_chart_sheet():
    # The test workbook with one more sheet, 6_BIEU_DO, a chart sheet showing a bar chart.
    wb=openpyxl.load_workbook(BytesIO(workbook_bytes()));chart=BarChart()
    chart.add_data(Reference(wb['3_TONG_KET'],min_col=9,min_row=5,max_row=5))
    wb.create_chartsheet('6_BIEU_DO').add_chart(chart)
    return saved(wb)


def chart_sheet_repeating_a_name(name,drawing=True):
    # with_chart_sheet() with one more worksheet entry, called name, for the part of 1_TIN_NHAN_GOC, and the chart
    # sheet after it renamed to name in capitals. openpyxl gives the chart sheet a free name, looking for the names
    # taken with a pattern compiled from the whole name. Without its drawing the chart sheet cannot be loaded.
    content=with_chart_sheet();first=sheet_part(content,'1_TIN_NHAN_GOC')
    def change(member,data):
        if member=='xl/workbook.xml':
            return replaced(data,b'<sheet name="6_BIEU_DO"',b'<sheet name="%s" sheetId="7" state="visible" '
                            b'r:id="rIdRepeat"/><sheet name="%s"'%(name.encode(),name.upper().encode()))
        if member=='xl/_rels/workbook.xml.rels':
            return replaced(data,b'</Relationships>',b'<Relationship Type="http://schemas.openxmlformats.org/'
                            b'officeDocument/2006/relationships/worksheet" Target="/%s" Id="rIdRepeat"/>'
                            b'</Relationships>'%first.encode())
        if member=='xl/chartsheets/_rels/sheet1.xml.rels' and not drawing:
            return replaced(data,b'/xl/drawings/drawing1.xml',b'/xl/drawings/missing.xml')
        return data
    return rewritten(content,change)


def png_header(width,height):
    # A PNG signature, the IHDR chunk of a picture this size and the start of an IDAT chunk: all Pillow reads to
    # open a picture.
    chunk=b'IHDR'+struct.pack('>IIBBBBB',width,height,8,0,0,0,0)
    return b'\x89PNG\r\n\x1a\n'+struct.pack('>I',13)+chunk+struct.pack('>I',crc32(chunk))+struct.pack('>I',0)+b'IDAT'


def chart_sheet_with_picture(height):
    # with_chart_sheet() with a picture 1 pixel wide and height pixels high in the chart sheet's drawing, which
    # openpyxl opens with Pillow while the workbook loads.
    picture=('<absoluteAnchor xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.'
             'openxmlformats.org/officeDocument/2006/relationships"><pos x="0" y="0"/><ext cx="1" cy="1"/><pic><nvPicPr>'
             '<cNvPr id="9" name="P"/><cNvPicPr/></nvPicPr><blipFill><a:blip r:embed="rIdPicture"/><a:stretch><a:fillRect/>'
             '</a:stretch></blipFill><spPr><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></spPr></pic><clientData/>'
             '</absoluteAnchor>')
    link=('<Relationship Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" '
          'Target="/xl/media/picture.png" Id="rIdPicture"/>')
    def change(member,data):
        if member=='xl/drawings/drawing1.xml':return replaced(data,b'</wsDr>',picture.encode()+b'</wsDr>')
        if member=='xl/drawings/_rels/drawing1.xml.rels':return replaced(data,b'</Relationships>',link.encode()+b'</Relationships>')
        return data
    return rewritten(with_chart_sheet(),change,[('xl/media/picture.png',png_header(1,height))])


def custom_property(name):
    # A docProps/custom.xml part holding one property whose type openpyxl does not know; it warns with its name.
    return ('docProps/custom.xml',b'<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-'
            b'properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><property '
            b'fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="%s"/></Properties>'%name.encode())


def text_property(attributes=''):
    # A docProps/custom.xml part holding one text property, as Excel writes one, with attributes added after the
    # three Excel writes.
    return ('docProps/custom.xml',b'<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/custom-'
            b'properties" xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes"><property '
            b'fmtid="{D5CDD505-2E9C-101B-9397-08002B2CF9AE}" pid="2" name="Phong_ban"'+attributes.encode()+
            b'><vt:lpwstr>Demo</vt:lpwstr></property></Properties>')


def emptied(name):
    # The test workbook with every row of the sheet called name deleted.
    wb=openpyxl.load_workbook(BytesIO(workbook_bytes()));wb[name].delete_rows(1,10)
    return saved(wb)


def central_record(content,member):
    # Where member's record starts in the central directory of the zip archive content.
    start=0
    while True:
        start=content.index(b'PK\x01\x02',start)
        length=int.from_bytes(content[start+28:start+30],'little')
        if content[start+46:start+46+length]==member.encode():return start
        start+=4


def zip_field(member,offset,value,size=2,content=None):
    # content (by default the test workbook) with one field of member's central directory record overwritten.
    data=bytearray(content or workbook_bytes());start=central_record(data,member)
    data[start+offset:start+offset+size]=value.to_bytes(size,'little')
    return bytes(data)


def name_not_utf8():
    # docProps/app.xml's name flagged as UTF-8 (general purpose bit 11) in the central directory, yet starting
    # with the byte 0xFF, which UTF-8 never uses.
    content=workbook_bytes();start=central_record(content,'docProps/app.xml')
    flags=int.from_bytes(content[start+8:start+10],'little')|0x800
    data=bytearray(zip_field('docProps/app.xml',8,flags,2,content));data[start+46]=0xFF
    return bytes(data)


def local_header(content,member):
    # Where member's local file header starts, as its central directory record says.
    start=central_record(content,member);local=int.from_bytes(content[start+42:start+46],'little')
    assert content[local:local+4]==b'PK\x03\x04';return local


def local_damaged(member,edit):
    # The test workbook with member's local file header passed through edit(data, where it starts).
    data=bytearray(workbook_bytes());edit(data,local_header(data,member));return bytes(data)


def flagged(member,bits):
    # The test workbook with more general purpose flag bits set in member's central directory record.
    content=workbook_bytes();start=central_record(content,member)
    return zip_field(member,8,int.from_bytes(content[start+8:start+10],'little')|bits,2,content)


def lost_signature(data,local):data[local:local+4]=b'PK\x00\x00'
def other_name(data,local):data[local+30]=ord('D')  # docProps/app.xml becomes DocProps/app.xml
def local_name_not_utf8(data,local):data[local+7]|=0x08;data[local+30]=0xFF  # flag bit 11 (UTF-8 name), then 0xFF


def deflate_data_damaged():
    # docProps/app.xml's compressed data opening with a deflate block of the reserved type 3.
    data=bytearray(workbook_bytes());local=local_header(data,'docProps/app.xml')
    data[local+30+int.from_bytes(data[local+26:local+28],'little')+int.from_bytes(data[local+28:local+30],'little')]=0x07
    return bytes(data)


def holding_less_than_declared(member):
    # The test workbook with member declaring one byte more than it holds; its checksum is still right.
    content=workbook_bytes()
    with ZipFile(BytesIO(content)) as archive:size=archive.getinfo(member).file_size
    return zip_field(member,24,size+1,4,content)


def holding_more_than_declared(member,extra):
    # The test workbook with extra after member's data, while the archive declares the size and checksum of
    # the data before it.
    content=workbook_bytes()
    with ZipFile(BytesIO(content)) as archive:data=archive.read(member)
    content=with_part(member,lambda old:old+extra,content)
    return zip_field(member,16,crc32(data),4,zip_field(member,24,len(data),4,content))


def missing_shared_string(row):
    # A cell of 3_TONG_KET that points at a shared string the workbook does not have.
    wb=openpyxl.load_workbook(BytesIO(workbook_bytes()));wb['3_TONG_KET'].cell(row,2,'MARK')
    def edit(data):
        old=b'<c r="B%d" t="inlineStr"><is><t>MARK</t></is></c>'%row;assert data.count(old)==1
        return data.replace(old,b'<c r="B%d" t="s"><v>999999</v></c>'%row)
    return with_sheet('3_TONG_KET',edit,saved(wb))


def chain(data,encoding='utf-8',separator=' ',before=''):
    # Sheet XML of 3_TONG_KET with a short chain of XML entities (harmless at this length) declared before its
    # root, each keyword followed by separator; before goes ahead of the document type.
    text=data.decode();start=text.index('<worksheet')
    declared=before+'<!DOCTYPE worksheet [<!ENTITY{0}a "Nhân viên Demo"><!ENTITY{0}b "&a;"><!ENTITY{0}c "&b;">]>'.format(separator)
    text=(text[:start]+declared+text[start:]).replace('>Nhân viên Demo<','>&c;<')
    if encoding!='utf-8':text=text.replace("encoding='UTF-8'",'encoding="UTF-16"').replace('encoding="UTF-8"','encoding="UTF-16"')
    return text.encode(encoding)


def entity_chain(encoding='utf-8',separator=' ',before=''):
    return with_sheet('3_TONG_KET',lambda data:chain(data,encoding,separator,before))


def sheet_stored_as(new_name,edit=None):
    # The test workbook with sheet 3_TONG_KET stored under new_name and passed through edit if given; its
    # relationship and content type follow it.
    content=workbook_bytes();old=sheet_part(content,'3_TONG_KET')
    def change(name,data):
        if name=='xl/_rels/workbook.xml.rels':
            targets=[(b'Target="/%s"'%old.encode(),b'Target="/%s"'%new_name.encode()),
                     (b'Target="%s"'%old[3:].encode(),b'Target="%s"'%new_name[3:].encode())]
            assert sum(data.count(before) for before,_ in targets)==1
            for before,after in targets:data=data.replace(before,after)
            return data
        if name=='[Content_Types].xml':return data.replace(b'PartName="/%s"'%old.encode(),b'PartName="/%s"'%new_name.encode())
        return data
    stream=BytesIO()
    with ZipFile(BytesIO(rewritten(content,change))) as source,ZipFile(stream,'w',ZIP_DEFLATED) as target:
        for item in source.infolist():
            data=source.read(item.filename)
            if item.filename==old:target.writestr(new_name,edit(data) if edit else data)
            else:target.writestr(item.filename,data)
    return stream.getvalue()


def nameless_sheet(data):
    assert data.count(b'name="1_TIN_NHAN_GOC" ')==1;return data.replace(b'name="1_TIN_NHAN_GOC" ',b'')


def unfinished(data):return data[:data.index(b'</sheetData>')]  # size and rows intact, document never closed
def before_rows(data):return data[:data.index(b'<row ')]          # cut before row 4, so headers() meets it
TOO_LONG=b'9'*4301  # more digits than Python turns into an int


# Each kind of damage, grouped by where the reader meets it. Every case must answer "invalid file".
DAMAGED={
    # opening the archive
    'zip asks for a newer zip version':lambda:zip_field('docProps/app.xml',6,255),
    'part name flagged as UTF-8 is not UTF-8':name_not_utf8,
    # reading every part back before parsing
    # (openpyxl never reads docProps/app.xml or customXml/, so only this stage meets the damage there)
    'part fails its checksum':lambda:zip_field('docProps/app.xml',16,0,4),
    'part data cannot be inflated':deflate_data_damaged,
    'part uses an unknown compression':lambda:zip_field('xl/workbook.xml',10,99),
    'part compressed with bzip2':lambda:compressed_with('docProps/app.xml',ZIP_BZIP2),
    'part compressed with LZMA':lambda:compressed_with('xl/workbook.xml',ZIP_LZMA),
    'part is flagged encrypted':lambda:zip_field('[Content_Types].xml',8,1),
    'local header lost its signature':lambda:local_damaged('docProps/app.xml',lost_signature),
    'local header names another part':lambda:local_damaged('docProps/app.xml',other_name),
    'part flagged as compressed patched data':lambda:flagged('docProps/app.xml',0x20),
    'part flagged as strongly encrypted':lambda:flagged('docProps/app.xml',0x40),
    'local name flagged as UTF-8 is not UTF-8':lambda:local_damaged('docProps/app.xml',local_name_not_utf8),
    'part holds less than it declares':lambda:holding_less_than_declared('docProps/app.xml'),
    'part the reader never parses holds more than it declares':lambda:holding_more_than_declared('docProps/app.xml',bytes(1<<20)),
    'part the reader parses holds more than it declares':lambda:holding_more_than_declared('xl/workbook.xml',b' '*1000),
    'part declares XML entities':entity_chain,
    'part declares XML entities in UTF-16':lambda:entity_chain('utf-16'),
    'part declares XML entities after a tab':lambda:entity_chain(separator='\t'),
    'part declares XML entities after a line break':lambda:entity_chain(separator='\n'),
    'part declares XML entities after a long comment':lambda:entity_chain(before='<!--'+'x'*2000+'-->'),
    'part the reader never parses declares XML entities':lambda:with_parts_added(
        ('customXml/item1.xml',b'<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "a">]><x>&a;</x>')),
    'relationships part declares an entity':lambda:with_doctype('xl/_rels/workbook.xml.rels','<!DOCTYPE Relationships [<!ENTITY a "a">]>'),
    'part declares an attribute default':lambda:with_doctype('[Content_Types].xml','<!DOCTYPE Types [<!ATTLIST q v CDATA "x">]>'),
    'part declares an attribute default in UTF-16':lambda:with_parts_added(
        ('customXml/item1.xml','<!DOCTYPE x [<!ATTLIST x v CDATA "x">]><x/>'.encode('utf-16-be'))),
    'part declares an element type':lambda:with_doctype(sheet_part(workbook_bytes(),'3_TONG_KET'),'<!DOCTYPE worksheet [<!ELEMENT worksheet ANY>]>'),
    'part declares a notation':lambda:with_doctype('xl/workbook.xml','<!DOCTYPE workbook [<!NOTATION n SYSTEM "n">]>'),
    'part declares an encoding the parser does not read itself':lambda:with_declaration(
        '<?xml version="1.0" encoding="windows-1252"?>'),
    # openpyxl.load_workbook
    'XML declaration holds a byte UTF-8 never uses':lambda:with_part(
        '[Content_Types].xml',declared_in_front(b'<?xml version="1.0\xff" encoding="UTF-8"?>')),
    'UTF-16 XML declaration holds a lone surrogate':lambda:with_part('[Content_Types].xml',utf16_declaring_a_lone_surrogate),
    'workbook part cut short':lambda:with_part('xl/workbook.xml',lambda data:data[:len(data)//2]),
    'sheet entry has no name':lambda:with_part('xl/workbook.xml',nameless_sheet),
    'sheet entry links to no part':lambda:with_part('xl/workbook.xml',lambda data:replaced(data,b'r:id="rId1"',b'r:id="rId99"')),
    'sheet state is not one Excel knows':lambda:with_part('xl/workbook.xml',lambda data:replaced(data,b'state="visible"',b'state="weird"')),
    'sheet is not XML':lambda:with_sheet('5_CTV',lambda data:b'not xml'),
    'required sheet is an empty chart sheet':lambda:chart_sheet_workbook('5_CTV',False),
    # a chart sheet carrying the name of a sheet that is read
    'required sheet is a chart sheet':lambda:chart_sheet_workbook('5_CTV',True),
    'review sheet is a chart sheet':lambda:chart_sheet_workbook('4_CAN_KIEM_TRA',True),
    # the header row (headers()); openpyxl also parses the row after it before it stops
    'sheet 2_CHAM_CONG cut before its first row':lambda:with_sheet('2_CHAM_CONG',before_rows),
    'column width entry without its first column':lambda:with_sheet('2_CHAM_CONG',lambda data:replaced(
        data,b'<sheetData',b'<cols><col max="1" width="9"/></cols><sheetData')),
    'header cell points at a missing shared string':lambda:missing_shared_string(4),
    'number too long to read just below the header row':lambda:with_sheet('3_TONG_KET',lambda data:replaced(
        data,b'<v>120</v>',b'<v>'+TOO_LONG+b'</v>')),
    # the rows (rows())
    'sheet 2_CHAM_CONG never closed':lambda:with_sheet('2_CHAM_CONG',unfinished),
    'sheet 3_TONG_KET never closed':lambda:with_sheet('3_TONG_KET',unfinished),
    'sheet 4_CAN_KIEM_TRA never closed':lambda:with_sheet('4_CAN_KIEM_TRA',unfinished),
    'sheet 5_CTV never closed':lambda:with_sheet('5_CTV',unfinished),
    'cell points at a missing shared string':lambda:missing_shared_string(6),
    'number too long to read further down':lambda:with_sheet('3_TONG_KET',lambda data:replaced(
        data,b'</sheetData>',b'<row r="6"><c r="I6" t="n"><v>'+TOO_LONG+b'</v></c></row></sheetData>')),
    'page margin is not a number':lambda:with_sheet('3_TONG_KET',lambda data:replaced(data,b'left="0.75"',b'left="wide"')),
}
# One case for each place the reader meets damage, sent through the routes.
ONE_PER_STAGE=['zip asks for a newer zip version','part uses an unknown compression',
               'part the reader parses holds more than it declares','part declares XML entities',
               'workbook part cut short','required sheet is a chart sheet',
               'header cell points at a missing shared string','sheet 3_TONG_KET never closed']


def peak_memory(read):
    # What read() returns, and the most memory Python allocated while it ran, beyond what was in use before.
    tracing=tracemalloc.is_tracing()
    if not tracing:tracemalloc.start()
    try:
        tracemalloc.reset_peak();before=tracemalloc.get_traced_memory()[0]
        result=read()
        return result,tracemalloc.get_traced_memory()[1]-before
    finally:
        if not tracing:tracemalloc.stop()


def test_groups_come_from_excel_sheets_and_exact_stored_values():
    value=read_workbook_summary(workbook_bytes(),'chamcong.xlsx')
    assert people(value)==EXPECTED
    assert value['pending']==1


def test_uncached_formula_is_unknown_not_zero():
    value=read_workbook_summary(workbook_bytes(True),'chamcong.xlsx')
    assert value['people'][0]['ot'] is None and value['missing_cached_values']


def test_sheet_without_header_row_reads_as_empty_not_error():
    # A summary sheet with fewer than four rows has no header row; it lists nobody, it is not a server error.
    wb=openpyxl.load_workbook(BytesIO(workbook_bytes()));wb['3_TONG_KET'].delete_rows(5)
    value=read_workbook_summary(saved(wb),'chamcong.xlsx')
    assert [(p['name'],p['classification']) for p in value['people']]==[('CTV Demo','contractor')]
    assert value['pending']==1


@pytest.mark.parametrize('declared',[b'',b'<dimension ref="A1"/>',b'<dimension ref="A:N"/>',b'<dimension ref="1:9"/>'],
                         ids=['no size','A1 placeholder','columns only','rows only'])
def test_rows_are_read_when_a_sheet_gives_no_real_size(declared):
    # Streaming writers leave the size out or write a placeholder; a size naming only columns or only rows gives
    # no count of the other. The rows are there all the same.
    value=summary(with_declared_size(declared))
    assert people(value)==EXPECTED and value['pending']==1


def test_formatting_past_the_declared_size_is_not_content():
    # Row heights and hidden rows are written as rows without cells, and a styled empty cell may sit past
    # the data. None of it is content past the limits: a sheet with a real size is read as it declares.
    wb=openpyxl.load_workbook(BytesIO(workbook_bytes()))
    wb['3_TONG_KET'].row_dimensions[MAX_ROWS+1].height=20;wb['4_CAN_KIEM_TRA'].row_dimensions[40000].hidden=True
    def styled_cell(data):
        assert data.count(b'</row></sheetData>')==1
        return data.replace(b'</row></sheetData>',b'<c r="DA9" s="0"/></row></sheetData>')
    value=summary(with_sheet('5_CTV',styled_cell,saved(wb)))
    assert people(value)==EXPECTED and value['pending']==1


def test_cells_stored_out_of_column_order_are_read_by_their_reference():
    def reverse(data):
        row=re.search(rb'(<row r="5"[^>]*>)(.*?)(</row>)',data)
        cells=re.findall(rb'<c r="[A-Z]+5".*?</c>',row[2]);assert len(cells)>1 and b''.join(cells)==row[2]
        return data.replace(row[0],row[1]+b''.join(reversed(cells))+row[3])
    value=summary(with_sheet('2_CHAM_CONG',reverse,with_sheet('3_TONG_KET',reverse)))
    assert people(value)==EXPECTED and value['people'][0]['count']==1


def test_limits_are_the_documented_ones():
    assert (MAX_ROWS,MAX_COLUMNS)==(30000,100)


def test_messages_are_the_documented_ones():
    # The other tests compare answers with these names, so they alone would not notice a changed or merged text.
    assert (INVALID_FILE,OVER_LIMIT,TOO_LARGE)==('File Excel không hợp lệ.','Workbook vượt giới hạn đọc tổng quan.',
                                                'Workbook quá lớn để hiển thị tổng quan.')


@pytest.mark.parametrize('declared,accepted',[(b'A1:CV30000',True),(b'A1:A30001',False),(b'A1:CW5',False)],
                         ids=['30000 rows, 100 columns','30001 rows','101 columns'])
def test_declared_size_is_held_to_the_limits(declared,accepted):
    content=with_declared_size(b'<dimension ref="%s"/>'%declared,'3_TONG_KET')
    if accepted:assert people(summary(content))==EXPECTED
    else:assert refused(content)==OVER_LIMIT


@pytest.mark.parametrize('content,declared',[(lambda:emptied('3_TONG_KET'),b'A1:CW5'),(workbook_bytes,b'A1:CW1')],
                         ids=['sheet without rows','one row'])
def test_declared_column_count_is_held_to_the_limit_by_itself(content,declared):
    # Neither sheet holds a row as wide as it declares, so only the declared size can be refused.
    assert refused(with_sheet('3_TONG_KET',lambda data:re.sub(rb'<dimension[^>]*/>',b'<dimension ref="%s"/>'%declared,data),
                              content()))==OVER_LIMIT


def test_sheet_holding_exactly_the_limits_is_read():
    content=streamed_workbook({'3_TONG_KET':MAX_ROWS-ROWS_HELD['3_TONG_KET']},extra_columns=MAX_COLUMNS-14)
    assert people(summary(content))==EXPECTED


@pytest.mark.parametrize('name',['2_CHAM_CONG','3_TONG_KET','4_CAN_KIEM_TRA','5_CTV'])
def test_row_limit_applies_to_what_each_sheet_holds_when_it_declares_no_size(name):
    assert refused(streamed_workbook({name:MAX_ROWS-ROWS_HELD[name]+1}))==OVER_LIMIT


def test_column_limit_applies_to_what_a_sheet_holds_when_it_declares_no_size():
    assert refused(streamed_workbook(extra_columns=MAX_COLUMNS-13))==OVER_LIMIT


@pytest.mark.parametrize('name',['2_CHAM_CONG','3_TONG_KET','4_CAN_KIEM_TRA','5_CTV'])
def test_column_limit_applies_to_each_sheet_that_declares_no_size(name):
    # No sheet declares a size; the sheet called name gets one more number in its row 5, in column CV or CW.
    def one_more(column):
        def edit(data):
            row=re.search(rb'(<row r="5"[^>]*>)(.*?)(</row>)',data)
            return data.replace(row[0],row[1]+row[2]+b'<c r="%s5" t="n"><v>1</v></c>'%column+row[3])
        return with_sheet(name,edit,with_declared_size(b''))
    assert refused(one_more(b'CW'))==OVER_LIMIT
    assert people(summary(one_more(b'CV')))==EXPECTED


def test_package_too_large_to_read_is_refused():
    with ZipFile(BytesIO(workbook_bytes())) as archive:parts=len(archive.namelist())
    padding=[(f'customXml/pad{index}.bin',b'') for index in range(1501-parts)]
    assert refused(with_parts_added(*padding))==TOO_LARGE
    # The size each part claims counts too, before anything is decompressed.
    assert refused(zip_field('xl/styles.xml',24,100*1024*1024+1,4))==TOO_LARGE


def test_package_exactly_at_the_size_limits_is_read():
    assert people(summary(parts_in_total(1500)))==EXPECTED
    content=workbook_bytes()
    with ZipFile(BytesIO(content)) as archive:held=sum(item.file_size for item in archive.infolist())
    # Filled with a byte no declaration mark holds: searching 100 MiB of zeros for the UTF-16 marks, which hold
    # zeros, takes seconds, and the time the search takes is not what this test is about.
    assert people(summary(with_padding(100*1024*1024-held,content,b'\xff')))==EXPECTED


def test_sizes_the_parts_declare_are_added_up():
    content=zip_field('xl/theme/theme1.xml',24,60*1024*1024,4,zip_field('xl/styles.xml',24,60*1024*1024,4))
    assert refused(content)==TOO_LARGE


def test_package_too_large_is_refused_before_its_parts_are_read_back():
    # Damage that only reading the parts back would meet does not come first...
    assert refused(zip_field('xl/styles.xml',24,100*1024*1024+1,4,zip_field('docProps/app.xml',16,0,4)))==TOO_LARGE
    # ...and memory stays small: the 101 MiB of zeros deflate to a fraction of a MiB.
    content=with_padding(101*1024*1024)
    answer,peak=peak_memory(lambda:refused(content))
    assert answer==TOO_LARGE and peak<8*1024*1024


def test_part_holding_more_than_it_declares_is_refused_without_inflating_it():
    # 32 MiB of zeros after a part's declared data. zipfile alone inflates a deflated part up to 1 GiB at a time
    # before it cuts the data to the declared size.
    content=holding_more_than_declared('docProps/app.xml',bytes(32*1024*1024))
    answer,peak=peak_memory(lambda:refused(content))
    assert answer==INVALID_FILE and peak<8*1024*1024


@pytest.mark.parametrize('damage',DAMAGED)
def test_damaged_workbook_is_an_invalid_file_not_a_server_error(damage):
    assert refused(DAMAGED[damage]())==INVALID_FILE


@pytest.mark.parametrize('mark,before',[('<!ENTITY'.encode(),1),('<!NOTATION'.encode('utf-16-le'),19)],
                         ids=['starting on the last byte of a piece','ending on the first byte of the next'])
def test_declaration_split_between_two_pieces_is_found(mark,before):
    # A part is searched a piece at a time; the longest mark is '<!NOTATION' in UTF-16, 20 bytes.
    data=b' '*(view.PIECE-before)+mark+b' a "a">'
    assert refused(with_parts_added(('customXml/item1.xml',data)))==INVALID_FILE


def test_package_declaring_a_dtd_is_refused_before_openpyxl_parses_it(monkeypatch):
    # The refusal protects openpyxl's XML parser. The answer alone cannot show that: openpyxl reads the short
    # chains of these tests without harm, and the file would be refused all the same.
    declaring,plain=entity_chain(),workbook_bytes()
    calls=[];real=openpyxl.load_workbook
    def spy(*args,**kwargs):calls.append(args);return real(*args,**kwargs)
    monkeypatch.setattr(view.openpyxl,'load_workbook',spy)
    assert refused(declaring)==INVALID_FILE and calls==[]
    assert people(summary(plain))==EXPECTED and len(calls)==1


def test_document_type_without_declarations_is_not_refused():
    # An image may carry a document type; only declarations inside one are refused.
    image=(b'<?xml version="1.0"?><!DOCTYPE svg PUBLIC "-//W3C//DTD SVG 1.1//EN" '
           b'"http://www.w3.org/Graphics/SVG/1.1/DTD/svg11.dtd"><svg xmlns="http://www.w3.org/2000/svg"/>')
    assert people(summary(with_parts_added(('xl/media/image1.svg',image))))==EXPECTED


@pytest.mark.parametrize('name',['xl/media/image9.png','xl/printerSettings/printerSettings9.bin',
                                 'xl/worksheets/sheet9.dat','xl/worksheets/sheet9'],
                         ids=['picture','printer settings','another extension','no extension'])
def test_sheet_stored_under_any_name_is_searched(name):
    # openpyxl finds a sheet through the relationships, whatever its name or extension: each package is a
    # workbook openpyxl reads, and it is refused for what it declares alone, a DTD or an encoding the parser
    # lacks, whose name is not kept either.
    assert people(summary(sheet_stored_as(name)))==EXPECTED
    assert refused(sheet_stored_as(name,chain))==INVALID_FILE
    encoding='X'+re.sub('[^A-Za-z0-9]','',name)+'a'*100000;before=long_codec_names()
    declared=declared_in_front(b'<?xml version="1.0" encoding="%s"?>'%encoding.encode())
    assert refused(sheet_stored_as(name,declared))==INVALID_FILE
    assert not long_codec_names()-before


def padded(data):return data+b' '*(2*view.PIECE)  # white space may follow the root element


@pytest.mark.parametrize('content',[lambda:with_sheet('3_TONG_KET',lambda data:padded(chain(data))),
                                    lambda:with_parts_added(('customXml/item1.xml',b' '*(2*view.PIECE+1)+
                                                             b'<!DOCTYPE x [<!ENTITY a "a">]><x>&a;</x>'))],
                         ids=['sheet of more than two pieces declares entities','declaration in the third piece'])
def test_declaration_in_a_part_of_more_than_two_pieces_is_found(content):
    assert refused(content())==INVALID_FILE


def test_sheet_of_more_than_two_pieces_is_read_when_it_declares_nothing():
    assert people(summary(with_sheet('3_TONG_KET',padded)))==EXPECTED


def long_codec_names():
    # The names longer than 40 characters that Python's codec registry keeps. It keeps every name it is asked
    # for, found or not, for the life of the process.
    return {name for name in encodings._cache if len(name)>40}


# An XML declaration naming an encoding the parser does not read itself, in each form and spelling the parser reads
# one (a sheet stored under another name: test_sheet_stored_under_any_name_is_searched).
FOREIGN_DECLARED={
    'UTF-8':declaring,
    'single quotes':lambda name:with_declaration("<?xml version='1.0' encoding='%s'?>"%name),
    'white space around encoding and its equals sign':lambda name:with_declaration(
        '<?xml version="1.0"\r\n\tencoding\t= \r\n"%s"?>'%name),
    'tab after xml':lambda name:with_declaration('<?xml\tversion="1.0" encoding="%s"?>'%name),
    'name holding an underscore and a period':lambda name:declaring(name+'_x.y'),
    'UTF-8 with a byte order mark':lambda name:declaring(name,bom=b'\xef\xbb\xbf'),
    'UTF-16 little endian':lambda name:declaring(name,codec='utf-16-le'),
    'UTF-16 little endian with a byte order mark':lambda name:declaring(name,codec='utf-16-le',bom=b'\xff\xfe'),
    'UTF-16 big endian':lambda name:declaring(name,codec='utf-16-be'),
    'UTF-16 big endian with a byte order mark':lambda name:declaring(name,codec='utf-16-be',bom=b'\xfe\xff'),
    'declaration longer than a piece':lambda name:with_declaration(
        '<?xml version="1.0"%s encoding="%s"?>'%(' '*(2*view.PIECE),name)),
    'sheet, parsed only while its rows are read':lambda name:declaring(name,sheet='3_TONG_KET'),
    'custom properties, which the reader parses itself':lambda name:with_parts_added(
        ('docProps/custom.xml',b'<?xml version="1.0" encoding="%s"?>'%name.encode()+text_property()[1])),
}


@pytest.mark.parametrize('form',FOREIGN_DECLARED)
def test_encoding_the_parser_lacks_is_refused_and_its_name_not_kept(form):
    # The parser asks Python's codec registry for any other encoding, so each upload could leave a name as large
    # as its parts behind. Each form names its own encoding, so none passes for a name an earlier one left.
    name='X'+re.sub('[^A-Za-z0-9]','',form)+'a'*100000;before=long_codec_names()
    assert refused(FOREIGN_DECLARED[form](name))==INVALID_FILE
    assert not long_codec_names()-before


@pytest.mark.parametrize('content',[
    lambda:with_declaration(EXCEL_DECLARATION),
    lambda:with_declaration("<?xml version='1.0' encoding='utf-8'?>",bom=b'\xef\xbb\xbf'),
    lambda:declaring('UTF-16',codec='utf-16-le',bom=b'\xff\xfe'),
    lambda:declaring('utf-16',codec='utf-16-be',bom=b'\xfe\xff',sheet='3_TONG_KET'),
    lambda:declaring('UTF-16LE',codec='utf-16-le'),
    lambda:declaring('utf-16be',codec='utf-16-be',sheet='3_TONG_KET'),
    lambda:declaring('ISO-8859-1'),
    lambda:declaring('us-ascii'),
    lambda:with_parts_added(('xl/media/image1.svg',b'<?xml version="1.0" encoding="iso-8859-1"?>'
                                                   b'<svg xmlns="http://www.w3.org/2000/svg"/>'))],
    ids=['as Excel writes it','UTF-8 with a byte order mark','UTF-16','sheet in UTF-16','UTF-16LE','sheet in UTF-16BE',
         'ISO-8859-1','US-ASCII','picture in ISO-8859-1'])
def test_encoding_the_parser_reads_itself_is_read(content):
    assert people(summary(content()))==EXPECTED


def compiled_holding(text):
    # The patterns re keeps compiled, in every cache it has, that hold text in any letter case.
    caches=[re._cache,getattr(re,'_cache2',{})]
    return [key for cache in caches for key in cache if text.upper() in str(key[1]).upper()]


@pytest.mark.parametrize('drawing',[True,False],ids=['read','refused while it loads'])
def test_name_a_chart_sheet_repeats_is_not_kept_compiled(drawing):
    # re keeps the last 512 patterns it compiled for the life of the process, among them the one openpyxl
    # compiles from a name a chart sheet repeats.
    name='Ten_Lap_Lai_'*500;content=chart_sheet_repeating_a_name(name,drawing)
    if drawing:assert people(summary(content))==EXPECTED
    else:assert refused(content)==INVALID_FILE
    assert not compiled_holding(name)


def test_name_a_chart_sheet_repeats_is_not_kept_compiled_when_the_workbook_is_refused_once_loaded():
    # The workbook loads, then lacks a required sheet.
    name='Ten_Lap_Lai_'*500
    def change(member,data):
        return replaced(data,b'<sheet name="5_CTV"',b'<sheet name="5_CTV_CU"') if member=='xl/workbook.xml' else data
    assert refused(rewritten(chart_sheet_repeating_a_name(name),change))=='File cần có sheet 2_CHAM_CONG, 3_TONG_KET và 5_CTV.'
    assert not compiled_holding(name)


def test_warnings_of_openpyxl_keep_no_text_of_the_file():
    # openpyxl warns with text from the file, here a custom property's name. Under the default filters that text
    # would be written out and kept for the life of the process in the registry of the module that warned.
    name='TEN_THUOC_TINH_'*5000
    assert people(summary(with_parts_added(custom_property(name))))==EXPECTED
    registry=getattr(custom_properties,'__warningregistry__',{})
    assert not [key for key in registry if isinstance(key,tuple) and name in str(key[0])]


def test_warnings_of_pillow_keep_no_text_of_the_file():
    # Pillow, which openpyxl opens a chart sheet's pictures with, warns of a picture larger than it expects with
    # its number of pixels. Without Pillow openpyxl leaves the pictures out.
    image=pytest.importorskip('PIL.Image')
    pixels=image.MAX_IMAGE_PIXELS+1;content=chart_sheet_with_picture(pixels)
    with warnings.catch_warnings(record=True) as shown:
        # Filters that show every warning once; catch_warnings puts the real ones back afterwards.
        warnings.resetwarnings();warnings.simplefilter('default')
        assert people(summary(content))==EXPECTED
    assert not [item for item in shown if str(pixels) in str(item.message)]
    registry=getattr(image,'__warningregistry__',{})
    assert not [key for key in registry if isinstance(key,tuple) and str(pixels) in str(key[0])]


def tiff_with_widths(count):
    # A TIFF picture whose only tag, the image width, holds count values in place of one.
    return b'II*\x00'+struct.pack('<LHHHLLL',8,1,256,3,count,26,0)+b'\x01\x00'*count


def test_warnings_of_pillow_s_format_plugins_keep_no_text_of_the_file():
    # Pillow's format plugins warn from their own modules, here the TIFF plugin with the count of a tag's values.
    plugin=pytest.importorskip('PIL.TiffImagePlugin')
    count=7919;picture=tiff_with_widths(count)
    content=rewritten(chart_sheet_with_picture(1),lambda member,data:picture if member=='xl/media/picture.png' else data)
    with warnings.catch_warnings(record=True) as shown:
        warnings.resetwarnings();warnings.simplefilter('default')
        assert people(summary(content))==EXPECTED
    assert not [item for item in shown if str(count) in str(item.message)]
    registry=getattr(plugin,'__warningregistry__',{})
    assert not [key for key in registry if isinstance(key,tuple) and str(count) in str(key[0])]


def test_warnings_of_every_module_of_pillow_are_kept_out():
    # The same without Pillow: every module of the package, whatever the warning's category.
    text='CHU_TU_FILE_'*100;registry={}
    with warnings.catch_warnings(record=True) as shown:
        warnings.resetwarnings();warnings.simplefilter('default')
        assert people(summary(workbook_bytes()))==EXPECTED  # the read puts its filters back in place
        for module in ('PIL.Image','PIL.TiffImagePlugin','PIL.PngImagePlugin'):
            warnings.warn_explicit(text,UserWarning,module.replace('.','/')+'.py',1,module=module,registry=registry)
    assert not [item for item in shown if text in str(item.message)]
    assert not [key for key in registry if isinstance(key,tuple)]


def test_custom_property_as_the_format_gives_it_is_read():
    # A property linked to a cell, with attributes in a namespace, which openpyxl drops.
    attributes=' linkTarget="Phong_ban" xml:lang="vi" x:ghi_chu="1" xmlns:x="urn:ghi-chu"'
    assert people(summary(with_parts_added(text_property(attributes))))==EXPECTED


def test_custom_property_with_an_attribute_the_format_lacks_is_refused_and_its_name_not_kept():
    # openpyxl would set the attribute on the object it builds for the property, under the attribute's name, and
    # CPython keeps the attribute names of a class's instances, up to 30, for the life of the process.
    name='THUOC_TINH_LA_'+'x'*(5<<20)
    assert refused(with_parts_added(text_property(f' {name}="1"')))==INVALID_FILE
    probe=''.join(['THUOC_TINH_LA_','x'*(5<<20)])  # an equal string of its own, interned only if no copy is kept
    assert sys.intern(probe) is probe


def test_read_leaves_the_warning_filters_alone_once_they_are_in_place(monkeypatch):
    # Each call of filterwarnings moves its filter in front of those the process added since, and empties the
    # warning registry of every module, so warnings already shown once would be shown again.
    summary(workbook_bytes())
    calls=[]
    monkeypatch.setattr(warnings,'filterwarnings',lambda *args,**kwargs:calls.append((args,kwargs)))
    assert people(summary(workbook_bytes()))==EXPECTED and calls==[]


SERIAL='4'*1000  # the digits of a date serial no date can hold
def warning_workbook():
    # The test workbook with two warnings of openpyxl that carry text of the file: a custom property of a type
    # openpyxl does not know (openpyxl.packaging.custom, while the workbook loads) and a date cell whose serial
    # value is no date (openpyxl.worksheet._reader, while the rows are read).
    wb=openpyxl.load_workbook(BytesIO(workbook_bytes()));wb['3_TONG_KET'].cell(5,20,1).number_format='yyyy-mm-dd'
    def edit(data):
        data,count=re.subn(rb'(<c r="T5"[^>]*>)<v>1</v>',rb'\g<1><v>'+SERIAL.encode()+rb'</v>',data);assert count==1
        return data
    return rewritten(with_sheet('3_TONG_KET',edit,saved(wb)),lambda name,data:data,[custom_property('DE_XUAT_THUOC_TINH')])


def test_only_the_warnings_of_openpyxl_are_kept_out():
    content=warning_workbook()
    with warnings.catch_warnings(record=True) as shown:
        # The filters of a process started with python -W default, -X dev or PYTHONWARNINGS=default, as they are
        # before its first read. Emptied first, so the test does not depend on what earlier tests or pytest's own
        # warnings plugin left in place; catch_warnings puts the real filters back afterwards.
        warnings.resetwarnings();warnings.simplefilter('default')
        assert people(summary(content))==EXPECTED
        warnings.warn('a warning of this application')
    texts=[str(item.message) for item in shown]
    assert not [text for text in texts if 'DE_XUAT_THUOC_TINH' in text or SERIAL in text]
    assert 'a warning of this application' in texts


def test_number_no_double_can_hold_is_unknown_not_an_error():
    # openpyxl refuses to write such a value, so it is put straight into the sheet XML.
    def edit(data):assert b'<v>120</v>' in data;return data.replace(b'<v>120</v>',b'<v>'+b'9'*400+b'</v>')
    value=summary(with_sheet('3_TONG_KET',edit))
    assert value['people'][0]['ot'] is None and value['missing_cached_values']
    assert people(value)[1]==EXPECTED[1]


@pytest.mark.parametrize('flag',[True,False])
def test_true_or_false_in_a_number_column_is_unknown_not_a_number(flag):
    wb=openpyxl.load_workbook(BytesIO(workbook_bytes()));wb['3_TONG_KET'].cell(5,9,flag)
    value=summary(saved(wb))
    assert value['people'][0]['ot'] is None and value['missing_cached_values']


def modern_contractor_totals(leaves):
    # 5_CTV in the newer layout: one event row per leave value, then the totals block ('Số phút OT').
    wb=openpyxl.load_workbook(BytesIO(workbook_bytes()));del wb['5_CTV'];ctv=wb.create_sheet('5_CTV')
    for column,title in enumerate(['Event ID','Họ tên','Số ngày nghỉ'],1):ctv.cell(4,column,title)
    for offset,leave in enumerate(leaves):ctv.cell(5+offset,1,f'E{offset}');ctv.cell(5+offset,2,'CTV Demo');ctv.cell(5+offset,3,leave)
    totals=5+len(leaves)
    ctv.cell(totals,2,'Số phút OT');ctv.cell(totals,3,'Số giờ OT')
    ctv.cell(totals+1,1,'CTV Demo');ctv.cell(totals+1,2,30);ctv.cell(totals+1,4,'CTV-1')
    return saved(wb)


@pytest.mark.parametrize('leaves,total',[([1,2,.5],3.5),([1,None,2],3),([1,'nửa ngày',2],3),([1e308,1e308],None)],
                         ids=['days add up','empty leave cell adds nothing','text in a leave cell adds nothing',
                              'total past the largest double'])
def test_contractor_leave_total_no_double_can_hold_is_unknown(leaves,total):
    value=summary(modern_contractor_totals(leaves))
    assert people(value)[1]==('CTV Demo','contractor',30,total)
    assert value['missing_cached_values'] is (total is None)


@pytest.mark.parametrize('leaves',[[10**308,10**308,.5],[10**308,10**308,.5,1],[10**308,10**308,.5,-10**308,-10**308]],
                         ids=['huge whole days then a half','then one more day','then the huge days taken back'])
def test_contractor_leave_total_past_a_double_stays_unknown(leaves):
    # Whole numbers written with all their digits add up exactly past the largest double; adding a fraction then
    # needs a double. openpyxl writes numbers with '%.16g', so the digits are put straight into the sheet XML.
    def exact(data):
        for leave in {v for v in leaves if type(v) is int and abs(v)>=10**16}:
            data=data.replace(b'<v>%s</v>'%(b'%.16g'%leave),b'<v>%d</v>'%leave)
        assert b'e+308' not in data
        return data
    value=summary(with_sheet('5_CTV',exact,modern_contractor_totals(leaves)))
    assert people(value)[1]==('CTV Demo','contractor',30,None)
    assert value['missing_cached_values'] is True


class BrokenCounter(view.Counter):
    def __getitem__(self,key):raise RuntimeError('synthetic defect')
def broken_checksum(*args):raise RuntimeError('synthetic defect')


@pytest.mark.parametrize('name,value,error',[('Counter',BrokenCounter,RuntimeError),('crc32',broken_checksum,RuntimeError),
                                             ('DTD_DECLARATIONS',('<!ENTITY',),TypeError),('PARSER_ENCODINGS',None,TypeError),
                                             ('PROPERTY_ATTRIBUTES',None,TypeError)],
                         ids=['reading the rows','checking a part','searching a part','checking an XML declaration',
                              'checking custom properties'])
def test_mistake_in_this_code_is_not_reported_as_a_bad_file(monkeypatch,name,value,error):
    # Only failures of the file become "invalid file"; a mistake in this module's own code stays an error. The
    # workbook opens with the declaration Excel writes and has a custom property, so the code that checks each runs.
    content=rewritten(with_declaration(EXCEL_DECLARATION),lambda member,data:data,[text_property()])
    monkeypatch.setattr(view,name,value)
    with pytest.raises(error):summary(content)


@pytest.mark.parametrize('content,name',[(b'invalid','x.xlsx'),(b'invalid','x.csv')])
def test_reject_invalid_workbook(content,name):
    with pytest.raises(ValueError):read_workbook_summary(content,name)


def test_upload_is_read_only_and_protected(tmp_path):
    app=create_app(tmp_path);client=app.test_client();services=app.extensions['services']
    before=services['sessions'].get_session('NONE')
    payload=workbook_bytes();token=re.search(r'name="csrf-token" content="([^"]+)"',client.get('/').get_data(as_text=True))[1]
    assert client.post('/api/dashboard/workbook-summary',data={'file':(BytesIO(payload),'demo.xlsx')}).status_code==403
    result=client.post('/api/dashboard/workbook-summary',headers={'X-CSRF-Token':token},data={'file':(BytesIO(payload),'demo.xlsx')})
    assert result.status_code==200 and result.get_json()['data']['people'][0]['classification']=='official'
    assert services['sessions'].get_session('NONE')==before
    with services['db']._get_connection() as conn:
        assert conn.execute('select count(*) from ai_results').fetchone()[0]==0
        assert conn.execute('select count(*) from export_sessions').fetchone()[0]==0


@pytest.mark.parametrize('damage',ONE_PER_STAGE)
def test_damaged_upload_is_answered_with_the_reason_not_a_server_error(tmp_path,caplog,damage):
    client=create_app(tmp_path).test_client()
    token=re.search(r'name="csrf-token" content="([^"]+)"',client.get('/').get_data(as_text=True))[1]
    with caplog.at_level(logging.ERROR):
        result=client.post('/api/dashboard/workbook-summary',headers={'X-CSRF-Token':token},data={'file':(BytesIO(DAMAGED[damage]()),'demo.xlsx')})
    assert result.status_code==400 and result.get_json()['error']==INVALID_FILE
    assert not [record for record in caplog.records if record.levelno>=logging.ERROR]


def test_session_workbook_is_read_without_reclassifying_records(tmp_path):
    app=create_app(tmp_path);services=app.extensions['services'];sid='DEMO-SHEET'
    services['sessions'].create_session(sid,10,2026)
    path=tmp_path/'outputs'/'sessions'/sid/'demo.xlsx';path.parent.mkdir(parents=True);content=workbook_bytes();path.write_bytes(content)
    services['sessions'].update_session(sid,status='exported',file_path=str(path))
    result=app.test_client().get(f'/api/export/{sid}/workbook-summary')
    assert result.status_code==200 and result.get_json()['data']['people'][0]['ot']==120
    assert hashlib.sha256(path.read_bytes()).digest()==hashlib.sha256(content).digest()


@pytest.mark.parametrize('damage',ONE_PER_STAGE)
def test_damaged_session_workbook_is_answered_with_the_reason(tmp_path,caplog,damage):
    app=create_app(tmp_path);services=app.extensions['services'];sid='DEMO-SHEET'
    services['sessions'].create_session(sid,10,2026)
    path=tmp_path/'outputs'/'sessions'/sid/'demo.xlsx';path.parent.mkdir(parents=True);content=DAMAGED[damage]();path.write_bytes(content)
    services['sessions'].update_session(sid,status='exported',file_path=str(path))
    with caplog.at_level(logging.ERROR):result=app.test_client().get(f'/api/export/{sid}/workbook-summary')
    assert result.status_code==400 and result.get_json()['error']==INVALID_FILE
    assert not [record for record in caplog.records if record.levelno>=logging.ERROR]
    assert path.read_bytes()==content


def test_missing_session_workbook_has_no_invented_totals(tmp_path):
    result=create_app(tmp_path).test_client().get('/api/export/NONE/workbook-summary')
    assert result.status_code==200 and result.get_json()['data']=={'available':False}
