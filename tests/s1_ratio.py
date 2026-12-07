import sys, openpyxl, datetime
p=sys.argv[1]; wb=openpyxl.load_workbook(p); ws=wb['Overview']
ws['B63']=datetime.time(3,4); ws['B63'].number_format='h:mm'   # what Excel does when someone types 3:4
wb.save(p)
