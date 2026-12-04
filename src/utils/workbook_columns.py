"""Move audit identifiers behind business columns and translate formula references."""
from copy import copy
import re
from openpyxl.utils.cell import get_column_letter, column_index_from_string


def arrange_export_columns(workbook):
    from .formula_cache import generated_totals
    from openpyxl.utils.cell import coordinate_from_string
    original_totals = generated_totals(workbook)
    orders = {}
    for sheet in workbook:
        width = sheet.max_column
        if sheet.title == '1_TIN_NHAN_GOC':
            order = [2, 3, 4, 5, 7]  # Keep evidence without displaying source IDs.
        elif sheet.title == '2_CHAM_CONG':
            order = [i for i in range(3, 24) if i not in (10,20)]
            order += [27] if width >= 27 else []
            order += [26]
        elif sheet.title == '3_TONG_KET':
            order = [1] + [i for i in range(3,min(width,14)+1) if i not in (9,10)] + [2]
        elif sheet.title == '4_CAN_KIEM_TRA':
            order = list(range(2, width + 1))
        elif sheet.title == '5_CTV':
            order = [2, 3, 4, 5, 13, 8, 10]
        else:
            order = list(range(1, width + 1))
        orders[sheet.title] = order
    maps = {name: {old: new for new, old in enumerate(order, 1)}
            for name, order in orders.items()}
    reference = re.compile(
        r"(?:(?:'([^']+)'|([A-Za-z0-9_]+))!)?(\$?)([A-Z]{1,3})(\$?\d+)"
        r"(?::(\$?)([A-Z]{1,3})(\$?\d+))?")

    def formula(value, sheet_name):
        def replace(match):
            target = match[1] or match[2] or sheet_name
            mapping = maps.get(target, {})
            def col(value):
                old = column_index_from_string(value)
                return get_column_letter(mapping.get(old, old))
            prefix = ("'" + match[1] + "'!" if match[1] else match[2] + '!' if match[2] else '')
            result = prefix + match[3] + col(match[4]) + match[5]
            if match[7]:
                result += ':' + match[6] + col(match[7]) + match[8]
            return result
        return reference.sub(replace, value)

    for sheet in workbook:
        order = orders[sheet.title]
        footer = None
        if sheet.title == '5_CTV':
            footer = next(r for r in range(5, sheet.max_row + 1)
                          if sheet.cell(r, 1).value == 'TỔNG THEO NGƯỜI')
            workbook._ctv_total_header = footer
        cells = {key: copy(cell) for key, cell in sheet._cells.items()}
        widths = {i: sheet.column_dimensions[get_column_letter(i)].width
                  for i in range(1, sheet.max_column + 1)}
        for merged in list(sheet.merged_cells.ranges):
            sheet.unmerge_cells(str(merged))
        sheet._cells.clear()
        sheet.column_dimensions.clear()
        last = max(row for row, _ in cells)
        for row in range(1, last + 1):
            row_order = [1] if row <= 2 else [2, 3, 4] if footer and row >= footer else order
            for dest, old in enumerate(row_order, 1):
                original = cells.get((row, old))
                if original is None:
                    continue
                cell = sheet.cell(row, dest)
                cell.value = formula(original.value, sheet.title) if original.data_type == 'f' else original.value
                cell.data_type = original.data_type
                cell._style = copy(original._style)
            if footer and row == footer:
                sheet.cell(row, 2, 'Số phút OT')
                sheet.cell(row, 3, 'Số giờ OT')
            elif footer and row > footer:
                # Original footer C is OT minutes. Leave days stay in detail.
                sheet.cell(row, 3, float(cells.get((row, 3)).value or 0) / 60)
        for dest, old in enumerate(order, 1):
            sheet.column_dimensions[get_column_letter(dest)].width = widths[old]
        if footer:
            sheet.auto_filter.ref = f'A4:{get_column_letter(len(order))}{max(5, footer - 3)}'
        if sheet.title == '2_CHAM_CONG':
            for old, label in ((18,'Số lần về sớm'),(19,'Số lần đi trễ'),
                               (27,'Số ngày nghỉ'),(28,'Nghỉ sinh lý (phút)')):
                if old in maps[sheet.title]:
                    sheet.cell(4,maps[sheet.title][old],label)
        elif sheet.title == '3_TONG_KET':
            for old, label in ((7,'Số lần về sớm'),(8,'Số lần đi trễ'),(14,'Tổng số ngày nghỉ')):
                if old in maps[sheet.title]:
                    sheet.cell(4,maps[sheet.title][old],label)
        elif sheet.title == '4_CAN_KIEM_TRA':
            sheet.cell(1,1,'CÁC TRƯỜNG HỢP CẦN KIỂM TRA')
            sheet.cell(4,maps[sheet.title][5],'Vấn đề cần xác nhận')
        elif sheet.title == '5_CTV':
            sheet.cell(4,4,'Số phút OT')
            sheet.cell(4,5,'Số giờ OT')
    workbook._export_column_maps = maps
    workbook._generated_totals = {}
    for index, values in original_totals.items():
        mapping=maps[workbook.worksheets[index-1].title]
        workbook._generated_totals[index]={}
        for address,value in values.items():
            column,row=coordinate_from_string(address)
            old=column_index_from_string(column)
            if old in mapping:
                workbook._generated_totals[index][f'{get_column_letter(mapping[old])}{row}']=value
    return maps
