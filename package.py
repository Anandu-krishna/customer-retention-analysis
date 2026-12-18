from zipfile import ZipFile,ZIP_DEFLATED
from pathlib import Path
files=['README.md','PILOT.md','requirements.txt','prepare.py','build.py','package.py','cohorts.sql','segments.sql','template.html','pilot.html','index.html','.gitignore','output/cohorts.csv','output/curve.csv','output/segments.csv','output/validation.json','output/audit.json']
with ZipFile('GrowthPulse-source.zip','w',ZIP_DEFLATED) as z:
    for file in files:
        z.write(file)
with ZipFile('GrowthPulse-source.zip') as z:
    assert z.testzip() is None and z.namelist()==files
