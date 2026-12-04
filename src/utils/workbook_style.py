"""Apply one complete grid/table layout after all personnel columns are added."""
from datetime import date, datetime
import re
from textwrap import wrap
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.table import Table, TableColumn, TableStyleInfo
from openpyxl.utils.cell import range_boundaries, get_column_letter


# Similar visible table widths for a desktop workspace. Keep narrow measures
# and spend the remaining space on names and source messages.
SHEET_WIDTHS = {
    '1_TIN_NHAN_GOC': [16, 9, 30, 87, 24],
    '2_CHAM_CONG': [12, 6, 12, 22, 10, 10, 18, 7, 6, 6, 6, 6, 6, 7, 6, 6, 7, 7, 7, 6, 34],
    '3_TONG_KET': [26, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 10.5, 36],
    '4_CAN_KIEM_TRA': [19, 14, 26, 31, 18, 59],
    '5_CTV': [26, 14, 12, 11, 11, 14, 79],
}

# Calibrated against the user's 1920px WPS screenshots: width 16 occupies
# about 160 screen pixels at 100%. The former 7px estimate undercounted it.
WPS_COLUMN_PIXELS = 10
WPS_TABLE_BUDGET = 1700


def wrapped_lines(value, width, size):
    """Conservative word wrapping with space reserved for padding/filter icons."""
    capacity = max(2, int((width * WPS_COLUMN_PIXELS - 12) / (size * .85)))
    return sum(max(1, len(wrap(line, width=capacity, replace_whitespace=False,
                              break_long_words=size<14, break_on_hyphens=False)))
               for line in str(value or '').split('\n'))


def finish_workbook_layout(workbook):
    from .formula_cache import generated_totals
    cached = generated_totals(workbook)
    rule = Side(style='thin',color='000000')
    outside = Side(style='medium',color='000000')
    fills = [PatternFill('solid',fgColor='EAF0F4'),PatternFill('solid',fgColor='F7F9FA')]
    header_fill = PatternFill('solid',fgColor='D8E6EF')

    def grid(row, col, first, end, width):
        return Border(left=outside if col==1 else rule,right=outside if col==width else rule,
                      top=outside if row==first else rule,bottom=outside if row==end else rule)

    def table(sheet, first, last, width, name):
        end = max(first+1,last)
        ref = f'A{first}:{get_column_letter(width)}{end}'
        existing = next(iter(sheet.tables.values()),None) if first==4 else None
        item = existing or Table(displayName=name,ref=ref)
        item.ref = ref
        item.tableColumns = [TableColumn(id=i,name=str(sheet.cell(first,i).value)) for i in range(1,width+1)]
        if item.autoFilter is not None:
            item.autoFilter.ref=ref
        item.tableStyleInfo=TableStyleInfo(name=None,showFirstColumn=False,
                                         showLastColumn=False,showRowStripes=False,showColumnStripes=False)
        if existing is None:
            sheet.add_table(item)
        for col in range(1,width+1):
            cell=sheet.cell(first,col)
            cell.value=str(cell.value or '').replace('?','').strip()
            cell.font=Font(name='Arial',size=14,bold=True,color='203A4A')
            cell.fill=header_fill
            cell.border=grid(first,col,first,end,width)
            cell.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
        # Table metadata must use the same cleaned names as the visible header.
        item.tableColumns = [TableColumn(id=i,name=str(sheet.cell(first,i).value)) for i in range(1,width+1)]
        header_lines=max(wrapped_lines(sheet.cell(first,col).value,
                         sheet.column_dimensions[get_column_letter(col)].width,14)
                         for col in range(1,width+1))
        sheet.row_dimensions[first].height=max(54,min(409,header_lines*20+22))
        for row in range(first+1,end+1):
            for col in range(1,width+1):
                cell=sheet.cell(row,col)
                header=str(sheet.cell(first,col).value or '').casefold()
                if ('lý do' in header) and isinstance(cell.value,str):
                    brief=re.sub(r'\s+',' ',cell.value).strip()
                    brief=re.sub(r'\b(\d{4})-(\d{2})-(\d{2})\b',r'\3/\2/\1',brief)
                    cell.value=brief if sheet.title=='3_TONG_KET' or len(brief)<=100 else brief[:97].rsplit(' ',1)[0]+'…'
                if isinstance(cell.value,str) and 'ngày' in header and not any(w in header for w in ('lý do','nội dung','tin nhắn')):
                    if re.fullmatch(r'\d{4}-\d{2}-\d{2}',cell.value):
                        try:
                            cell.value=datetime.strptime(cell.value,'%Y-%m-%d')
                        except ValueError:
                            pass  # Preserve invalid AI dates in the review sheet.
                    elif 'liên quan' in header:
                        cell.value=re.sub(r'\b(\d{4})-(\d{2})-(\d{2})\b',r'\3/\2/\1',cell.value)
                        cell.value=cell.value.replace(', ', '\n')
                cell.fill=fills[(row-first-1)%2]
                cell.border=grid(row,col,first,end,width)
                cell.font=Font(name='Arial',size=12,color='202632')
                numeric=isinstance(cell.value,(int,float,date,datetime)) or cell.data_type=='f'
                cell.alignment=Alignment(horizontal='center' if numeric else 'left',
                    vertical='top' if isinstance(cell.value,str) and len(cell.value)>100 else 'center',
                    wrap_text=True)
                if sheet.title=='4_CAN_KIEM_TRA' and 'ngày gửi' in header:
                    # WPS can render multiline numeric date formats as ####.
                    # This audit-only timestamp is display text, not a formula input.
                    stamp=cell.value if isinstance(cell.value,datetime) else None
                    if isinstance(cell.value,str) and re.fullmatch(r'\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2}',cell.value):
                        stamp=datetime.strptime(cell.value,'%d/%m/%Y %H:%M:%S')
                    if stamp is not None:
                        cell.value=stamp.strftime('%d/%m/%Y\n%H:%M:%S')
                        cell.data_type='s'
                        cell.number_format='@'
                        cell.alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
                elif isinstance(cell.value,(date,datetime)):
                    cell.number_format='dd/mm/yyyy'
                if type(cell.value) in (int,float):
                    cell.number_format='[$-42A]#,##0' if float(cell.value).is_integer() else '[$-42A]#,##0.##'
                elif cell.data_type=='f':
                    value=cached.get(workbook.index(sheet)+1,{}).get(cell.coordinate)
                    cell.number_format='[$-42A]#,##0' if value is not None and float(value).is_integer() else '[$-42A]#,##0.##'
            lines=max([1]+[wrapped_lines(sheet.cell(row,col).value,
                                sheet.column_dimensions[get_column_letter(col)].width,12)
                           for col in range(1,width+1) if sheet.cell(row,col).data_type!='f'])
            # Excel's row height limit is 409 points; do not clip ordinary
            # multiline reports at the former 120-point presentation cap.
            sheet.row_dimensions[row].height=min(409,max(32,lines*18+12))
            if any('\n' in str(sheet.cell(row,col).value or '') for col in range(1,width+1)):
                sheet.row_dimensions[row].height=max(42,sheet.row_dimensions[row].height)

    for sheet in workbook:
        width=sheet.max_column
        last=sheet.max_row
        sheet.sheet_properties.tabColor='B7D3E8'
        sheet.sheet_view.showGridLines=False
        for col in range(1,width+1):
            header=str(sheet.cell(4,col).value or '')
            normalized=header.casefold()
            target=11
            if any(word in normalized for word in ('nội dung','tin nhắn')): target=50
            elif any(word in normalized for word in ('lý do','ghi chú','vấn đề','căn cứ','diễn giải')): target=30
            elif any(word in normalized for word in ('nhân viên','họ tên','người gửi')): target=26
            elif 'id' in normalized: target=20
            elif any(word in normalized for word in ('loại','hình thức','xử lý','trạng thái')): target=16
            elif header=='Giờ gửi': target=10
            elif 'ngày gửi' in normalized: target=18
            elif 'ngày sự kiện' in normalized or header=='Ngày chấm công': target=16
            sheet.column_dimensions[get_column_letter(col)].width=target
        profile=SHEET_WIDTHS.get(sheet.title)
        if sheet.title=='2_CHAM_CONG' and width==20:
            profile=profile[:19]+profile[20:]
        elif sheet.title=='3_TONG_KET' and width==11:
            profile=profile[:10]+profile[11:]
        if profile and len(profile)==width:
            for col,target in enumerate(profile,1):
                sheet.column_dimensions[get_column_letter(col)].width=target
        if sheet.title=='5_CTV':
            _,_,_,detail_end=range_boundaries(sheet.auto_filter.ref)
            total_header=workbook._ctv_total_header
            table(sheet,4,detail_end,width,'CTVDetailsTable')
            table(sheet,total_header,last,3,'CTVSummaryTable')
            sheet.auto_filter.ref=f'A4:{get_column_letter(width)}{max(5,detail_end)}'
        else:
            table(sheet,4,last,width,'Data'+sheet.title.replace('_','')+'Table')
            sheet.auto_filter.ref=f'A4:{get_column_letter(width)}{max(5,last)}'
        # Do not split a merged title across a frozen first-column pane.
        sheet.freeze_panes='A5'
        # Leave horizontal margin for the row gutter, scrollbar and WPS UI.
        # Do not mistake logical 96dpi pixels for this display's screen pixels.
        pixels=sum(sheet.column_dimensions[get_column_letter(col)].width*WPS_COLUMN_PIXELS
                   for col in range(1,width+1))
        zoom=max(80,min(100,int(WPS_TABLE_BUDGET/pixels*100)//5*5))
        sheet.sheet_view.zoomScale=zoom
        sheet.sheet_view.zoomScaleNormal=zoom
        sheet.sheet_view.topLeftCell='A1'
        for selection in sheet.sheet_view.selection:
            selection.activeCell='A1'
            selection.sqref='A1'
        for merged in list(sheet.merged_cells.ranges):
            if merged.min_row<=2:
                sheet.unmerge_cells(str(merged))
        for row in (1,2):
            sheet.merge_cells(start_row=row,start_column=1,end_row=row,end_column=width)
        sheet['A1']=re.sub(r'\b(?:BẢN TẠM|GHI TẠM)\b\s*[—–:-]?\s*','',str(sheet['A1'].value or ''),flags=re.I)
        sheet['A1'].font=Font(name='Arial',size=20,bold=True,color='203A4A')
        sheet['A1'].alignment=Alignment(horizontal='center',vertical='center',wrap_text=True)
        sheet.row_dimensions[1].height=44
        sheet['A2'].font=Font(name='Arial',size=12,italic=True,color='566171')
        sheet['A2']=''
        sheet['A2'].alignment=Alignment(horizontal='left',vertical='center',wrap_text=True)
        sheet.row_dimensions[2].height=8
        sheet.print_area=f'A1:{get_column_letter(width)}{sheet.max_row}'
        sheet.print_title_rows='1:4'
        sheet.print_options.horizontalCentered=True
        sheet.sheet_properties.pageSetUpPr.fitToPage=True
        sheet.page_setup.orientation='landscape'
        sheet.page_setup.paperSize=sheet.PAPERSIZE_A3 if width>15 else sheet.PAPERSIZE_A4
        sheet.page_setup.fitToWidth=1
        sheet.page_setup.fitToHeight=0
