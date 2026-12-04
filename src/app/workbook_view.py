"""Read existing Excel sheets for overview display; never classify or write payroll."""
from collections import Counter
from copy import copy
from io import BytesIO
import hashlib
from math import isfinite
from pathlib import Path
import re
import warnings
from xml.parsers import expat
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
from zlib import crc32
import openpyxl
from flask import jsonify, request


INVALID_FILE='File Excel không hợp lệ.'
OVER_LIMIT='Workbook vượt giới hạn đọc tổng quan.'
TOO_LARGE='Workbook quá lớn để hiển thị tổng quan.'
MAX_ROWS,MAX_COLUMNS=30000,100
# The start of every kind of DTD declaration, in every encoding the XML parser reads (UTF-8 and the
# ASCII-compatible ones, UTF-16 in both byte orders).
DTD_DECLARATIONS=tuple(keyword.encode(codec) for keyword in ('<!ENTITY','<!ATTLIST','<!ELEMENT','<!NOTATION')
                       for codec in ('utf-8','utf-16-le','utf-16-be'))
# How a part that opens with an XML declaration starts, in each of those encodings, with or without the
# byte order mark the parser looks for.
XML_DECLARATION_STARTS=tuple((codec,mark+'<?xml'.encode(codec)) for codec,bom in
                             (('utf-8',b'\xef\xbb\xbf'),('utf-16-le',b'\xff\xfe'),('utf-16-be',b'\xfe\xff'))
                             for mark in (b'',bom))
# The encodings the parser reads by itself, compared as it compares them; for any other name it turns to
# Python's codec registry.
PARSER_ENCODINGS={'UTF-8','UTF-16','UTF-16LE','UTF-16BE','ISO-8859-1','US-ASCII'}
# An encoding named in an XML declaration, as the parser accepts it.
ENCODING_DECLARED=re.compile(r'encoding[\t\n\r ]*=[\t\n\r ]*(["\'])([A-Za-z0-9._-]*)\1')
PIECE=1<<20  # how much of a part is inflated at a time while the package is checked
# The filters _quiet_libraries() keeps in place, in the form warnings.filterwarnings stores them.
QUIET_LIBRARIES=tuple(('ignore',None,Warning,re.compile(module),0) for module in ('openpyxl','PIL'))
# The only part openpyxl reads custom document properties from, and the attributes the format gives a property
# (openpyxl drops attributes in a namespace).
CUSTOM_PROPERTIES='docProps/custom.xml'
PROPERTY_ATTRIBUTES={'fmtid','pid','name','linkTarget'}


def _pieces(archive,entry):
    """Yield one part of the package a piece at a time, refusing it unless it holds what the archive declares.

    zipfile inflates a deflated part up to 1 GiB at a time, and a bzip2 or LZMA part whole, before it cuts
    the data to the size the archive declares; the declared sizes alone bound nothing. Excel stores parts
    stored or deflated, so any other compression is refused before anything is inflated. The rest are read
    a piece at a time, never asking for more than one byte past the declared size, so zlib inflates only a
    few KiB past it before a part holding more is refused; every part must hold exactly its declared size
    and checksum. Once every part has passed, openpyxl cannot meet more data than the declared sizes allow.
    """
    if entry.compress_type not in (ZIP_STORED,ZIP_DEFLATED):raise ValueError(INVALID_FILE)
    # Read one byte past the declared size, and check the checksum here, over all that is read.
    probe=copy(entry);probe.file_size=entry.file_size+1;probe.CRC=None
    size=crc=0
    # A part that cannot be read back (damaged data, encryption, a header that does not match) is damage.
    try:part=archive.open(probe)
    except Exception as error:raise ValueError(INVALID_FILE) from error
    with part:
        while True:
            # zlib inflates all that is asked for (4 KiB at least) before zipfile cuts it to the size.
            try:piece=part.read(min(PIECE,entry.file_size+1-size))
            except Exception as error:raise ValueError(INVALID_FILE) from error
            if not piece:break
            size+=len(piece)
            if size>entry.file_size:raise ValueError(INVALID_FILE)
            crc=crc32(piece,crc)
            yield piece
    if size!=entry.file_size or crc!=entry.CRC:raise ValueError(INVALID_FILE)


def _names_foreign_encoding(piece):
    """Whether the first piece of a part opens with an XML declaration naming an encoding the parser lacks.

    For an encoding it does not read itself, the XML parser bundled with Python asks Python's codec
    registry, which keeps every name it does not know for the life of the process: each upload could leave
    a name as large as its parts behind. Excel writes UTF-8, and the package format allows only UTF-8 and
    UTF-16, so any name the parser does not read itself is refused, and so is a declaration that does not
    end within the first piece.
    """
    for codec,start in XML_DECLARATION_STARTS:
        if piece.startswith(start):break
    else:return False
    # The declaration ends at the first '?>' that starts on a character of its encoding.
    width=len('?'.encode(codec));close='?>'.encode(codec);end=piece.find(close)
    while end>=0 and end%width:end=piece.find(close,end+1)
    if end<0:return True
    declaration=piece[:end].decode('latin-1' if width==1 else codec,'replace')
    return any(name.upper() not in PARSER_ENCODINGS for _,name in ENCODING_DECLARED.findall(declaration))


def _unsafe_to_parse(archive,entries):
    """Whether a part holds what the XML parser must not meet; parts that fail _pieces are refused.

    The XML parser bundled with Python reads a DTD found inside a part. Before expat 2.7.0 it expands
    nested entities recursively on the C stack (CVE-2024-8176): a chain of ten thousand of them in a 50 KB
    upload ends the whole server process, with no exception to answer. A declared attribute default is
    copied into every element that leaves the attribute out, so an 8 KB upload can ask for gigabytes.
    Before expat 2.8.1 attribute declarations cost time that grows with the square of their number while
    every other thread of the process waits (CVE-2026-45186). An Office file declares nothing of the kind,
    and the package format forbids it, so a part whose bytes hold the start of any declaration is refused
    before openpyxl parses anything, even where no parser would read it, in a comment, CDATA or a picture.
    So is a part whose XML declaration names an encoding the parser lacks (_names_foreign_encoding).
    Every part is searched, since a sheet can be stored under any name.
    """
    overlap=max(map(len,DTD_DECLARATIONS))-1  # a declaration may start in one piece and end in the next
    for entry in entries:
        tail=b''
        for index,piece in enumerate(_pieces(archive,entry)):
            if index==0 and _names_foreign_encoding(piece):return True
            window=tail+piece
            if any(mark in window for mark in DTD_DECLARATIONS):return True
            tail=window[-overlap:]
    return False


def _names_unknown_property_attribute(archive):
    """Whether a custom document property carries an attribute the format does not give it.

    openpyxl sets every attribute of a <property> that has no namespace on the object it builds for it, under the
    attribute's own name, and CPython keeps the attribute names of a class's instances, up to 30, for the life of
    the class. One upload answered as an ordinary workbook could leave a name of up to 100 MiB in the process for
    good, ten of them close to 1 GiB. Only the attributes the format defines are let through. Called once
    _unsafe_to_parse has passed, so the part holds no DTD and no encoding the parser lacks; damage the parser
    meets is left to openpyxl, which meets it too and refuses the file.
    """
    try:entry=archive.getinfo(CUSTOM_PROPERTIES)
    except KeyError:return False
    found=False
    def start(name,attributes):
        nonlocal found
        # Names in a namespace arrive as 'namespace}name'; an attribute without one never holds '}'.
        if name.rpartition('}')[2]=='property' and any(
                '}' not in key and key not in PROPERTY_ATTRIBUTES for key in attributes):found=True
    parser=expat.ParserCreate(namespace_separator='}')
    parser.StartElementHandler=start
    try:
        for piece in _pieces(archive,entry):
            parser.Parse(piece,False)
            if found:return True
        parser.Parse(b'',True)
    except expat.ExpatError:pass
    return found


def _quiet_libraries():
    """Keep the warnings of the libraries that read the file, which carry text from it, out of the process.

    openpyxl warns with text taken from the file, such as a custom property's name or a cell's date value,
    and Pillow, which opens the pictures of a chart sheet for openpyxl, with a picture's size. Under the
    default filters each distinct text is written to stderr and kept for the life of the process in the
    registry of the module that warned, so every upload can leave as much memory behind as its size
    allows. The filters are process-wide, since catch_warnings, the only per-call way, is not thread-safe.
    Each is added at the first read, and again whenever something has taken it out since.
    """
    for item in QUIET_LIBRARIES:
        if item not in warnings.filters:warnings.filterwarnings('ignore',module=item[3].pattern)


def _parsed(iterator):
    """Yield from an openpyxl iterator; a failure of its parser means the file is damaged.

    A read-only sheet is parsed lazily, so damage inside a sheet surfaces while its rows are read,
    after load_workbook has returned. Only the parser's own step is guarded: a mistake in the code
    that consumes the rows still surfaces as an error of this application, not as a bad file.
    """
    while True:
        try:item=next(iterator)
        except StopIteration:return
        except Exception as error:raise ValueError(INVALID_FILE) from error
        yield item


def read_workbook_summary(content, filename):
    if not str(filename).lower().endswith('.xlsx'):
        raise ValueError('Chọn file bảng chấm công .xlsx.')
    # openpyxl and zipfile report a damaged or unsupported file with many unrelated exception types
    # (ParseError, AttributeError, TypeError, NotImplementedError...). The cause is the file the
    # person chose, so every failure to open it is answered as an invalid file, not a server error.
    try:
        archive=ZipFile(BytesIO(content))
    except Exception as error:
        raise ValueError(INVALID_FILE) from error
    with archive:
        entries=archive.infolist()
        if len(entries)>1500 or sum(e.file_size for e in entries)>100*1024*1024:
            raise ValueError(TOO_LARGE)
        # Every part is read back before openpyxl parses anything. _pieces guards only the library's own
        # steps, so a mistake in this module's code stays an error of the application, not a bad file.
        unsafe=_unsafe_to_parse(archive,entries) or _names_unknown_property_attribute(archive)
    if unsafe:raise ValueError(INVALID_FILE)
    _quiet_libraries()
    try:
        workbook=openpyxl.load_workbook(BytesIO(content),data_only=True,read_only=True,keep_links=False)
    except Exception as error:
        re.purge()  # as after a read, below
        raise ValueError(INVALID_FILE) from error
    try:
        needed={'2_CHAM_CONG','3_TONG_KET','5_CTV'}
        if not needed.issubset(workbook.sheetnames):
            raise ValueError('File cần có sheet 2_CHAM_CONG, 3_TONG_KET và 5_CTV.')
        def sheet(name):
            value=workbook[name]
            # A chart sheet may carry a required name; it has no rows to read.
            if not hasattr(value,'iter_rows'):raise ValueError(INVALID_FILE)
            if value.max_row is None or value.max_column is None or (value.max_row,value.max_column)==(1,1):
                # No size, or the A1 placeholder that streaming writers put before rows they have not
                # written yet; openpyxl would stop reading at it. Read what the sheet really holds, and
                # let rows() apply the limits to that. A sheet with a real size is read as declared.
                value.reset_dimensions()
            elif value.max_row>MAX_ROWS or value.max_column>MAX_COLUMNS:raise ValueError(OVER_LIMIT)
            return value
        def rows(name):
            for count,row in enumerate(_parsed(sheet(name).iter_rows(values_only=True)),1):
                if count>MAX_ROWS or len(row)>MAX_COLUMNS:raise ValueError(OVER_LIMIT)
                yield row
        def cell(row,index):return row[index-1] if len(row)>=index else None
        def number(value):
            # bool is an int in Python. A number no double can hold is not an Excel number: unknown, like inf.
            if isinstance(value,bool) or not isinstance(value,(int,float)):return None
            try:return value if isfinite(value) else None
            except OverflowError:return None
        def text(value):return str(value or '').strip()
        def total(value,addend):
            # Python adds an int too large for a double to a float with an OverflowError; such a total
            # is unknown, like a single number no double can hold.
            try:return value+addend
            except OverflowError:return float('inf')
        def headers(name):
            # A sheet shorter than four rows has no header row.
            row=next(_parsed(sheet(name).iter_rows(min_row=4,max_row=4)),())
            return {text(c.value): c.column for c in row if c.value}
        detail_columns=headers('2_CHAM_CONG')
        events=Counter();seen=set()
        for index,row in enumerate(rows('2_CHAM_CONG'),1):
            if index<5:continue
            identity=text(cell(row,detail_columns.get('Nhân viên',6)))
            event=str(index) if detail_columns and 'Event ID' not in detail_columns else text(cell(row,detail_columns.get('Event ID',1)))
            if identity and event and (identity,event) not in seen:events[identity]+=1;seen.add((identity,event))
        people=[]
        summary_columns=headers('3_TONG_KET')
        for index,row in enumerate(rows('3_TONG_KET'),1):
            if index<5:continue
            name=text(cell(row,1))
            if name:
                people.append(dict(id='—',name=name,classification='official',
                    ot=number(cell(row,summary_columns.get('OT thực tế (phút)',summary_columns.get('OT tính lương (phút)',9)))),
                    leave=number(cell(row,summary_columns.get('Tổng số ngày nghỉ',summary_columns.get('Tổng ngày nghỉ (mọi loại)',14)))),
                    count=events[name],sheet='3_TONG_KET'))
        contractor_counts=Counter();contractor_leave=Counter();in_totals=False;modern_totals=False
        contractor_columns=headers('5_CTV')
        contractor_seen=set()
        for index,row in enumerate(rows('5_CTV'),1):
            if index<5:continue
            first=text(cell(row,1))
            if first.upper()=='TỔNG THEO NGƯỜI':in_totals=True;continue
            if (text(cell(row,3))=='Tổng số giờ' and text(cell(row,4))=='Mã nhân sự') or (
                    text(cell(row,2))=='Số phút OT' and text(cell(row,3))=='Số giờ OT'):
                in_totals=True;modern_totals=True;continue
            if in_totals:
                name=text(cell(row,1 if modern_totals else 2))
                identity=(text(cell(row,4)) or f'CTV-{index}') if modern_totals else first
                if identity and name:people.append(dict(id=identity,name=name,classification='contractor',
                    ot=number(cell(row,2 if modern_totals else 3)),
                    leave=number(contractor_leave[name]) if modern_totals else number(cell(row,4)),
                    count=contractor_counts[name],sheet='5_CTV'))
            else:
                event=str(index) if contractor_columns and 'Event ID' not in contractor_columns else text(cell(row,contractor_columns.get('Event ID',1)))
                name=text(cell(row,contractor_columns.get('Họ tên',2)))
                if event and name and event not in contractor_seen:
                    contractor_seen.add(event)
                    contractor_counts[name]+=1
                    if 'Số ngày nghỉ' in contractor_columns:
                        contractor_leave[name]=total(contractor_leave[name],number(cell(row,contractor_columns['Số ngày nghỉ'])) or 0)
        pending=0
        if '4_CAN_KIEM_TRA' in workbook.sheetnames:
            status_column=headers('4_CAN_KIEM_TRA').get('Cách xử lý hiện tại',6)
            for index,row in enumerate(rows('4_CAN_KIEM_TRA'),1):
                if index>=5 and 'cần kiểm tra' in text(cell(row,status_column)).casefold():pending+=1
        return dict(available=True,filename=Path(filename).name,people=people,pending=pending,
                    source='excel',missing_cached_values=any(p['ot'] is None or p['leave'] is None for p in people))
    finally:
        # When a chart sheet's name repeats another sheet's name, openpyxl compiles a pattern holding the
        # whole name, and re keeps its last 512 compiled patterns for the life of the process; dropping
        # them leaves no text of the file behind. Others are compiled again when next needed.
        re.purge();workbook.close()


def register_workbook_view(app,sessions,export):
    @app.get('/api/export/<sid>/workbook-summary')
    def workbook_summary(sid):
        session=sessions.get_session(sid)
        if not session or session.get('status')!='exported' or not session.get('file_path'):
            return jsonify(success=True,data={'available':False})
        path=export.session_file(session)
        if not path:return jsonify(success=True,data={'available':False})
        content=path.read_bytes()
        if session.get('file_hash') and hashlib.sha256(content).hexdigest()!=session['file_hash']:
            raise ValueError('File đã thay đổi sau khi xuất; chọn bản Excel cần xem bằng nút Đọc file Excel.')
        return jsonify(success=True,data=read_workbook_summary(content,path.name))

    @app.post('/api/dashboard/workbook-summary')
    def uploaded_workbook_summary():
        file=request.files.get('file')
        if file is None:raise ValueError('Chọn file Excel để hiển thị.')
        # Kept in memory only; no database, source message or Excel file is changed.
        return jsonify(success=True,data=read_workbook_summary(file.read(),file.filename))
