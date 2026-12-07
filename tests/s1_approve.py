"""Add approvals to a Skill 1 package. Usage: s1_approve.py <xlsx> <gate1_version> <gate2_status> [count_mismatch]"""
import sys, openpyxl
p,g1v,g2=sys.argv[1],sys.argv[2],sys.argv[3]
wb=openpyxl.load_workbook(p); al=wb['Approval Log']
rows={al[f'A{r}'].value:r for r in range(6,10)}
for name,ver,st in [('Art Direction Approval','AD-v01','Approved'),('Gate 1 — Book Plan',g1v,'Approved'),('Gate 2 — Visual Reference Package','VP-v01',g2)]:
    r=rows[name]; al[f'C{r}']=ver; al[f'E{r}']=st; al[f'F{r}']='Art lead'
if len(sys.argv)>4: wb['Character Plan']['S6']=4
wb.save(p)
