"""Pack native furniture as an independent SP overlay, using verified V2 mount pattern."""
from pathlib import Path
import sys, shutil, json, zipfile, hashlib
root=Path(__file__).resolve().parent
sys.path.insert(0,sys.argv[1])
from rpf7 import build_rpf, read_rpf
build=root/'build';native=build/'native'
name='dyza16hondav3';device='dlc_'+name
work=build/'pack'; stream=work/'stream'; dlc=work/'dlc';stream.mkdir(parents=True,exist_ok=True);(dlc/'x64').mkdir(parents=True,exist_ok=True)
assets=['dyzh3_pad.ydr','dyzh3_counter.ydr','dyzh3_rack.ydr','dyzh3_sofa.ydr','dyzh3_table.ydr','dyzh3_service.ydr','dyzh3_props.ytyp']
for n in assets:
    p=native/n
    assert p.read_bytes()[:4]==b'RSC7'
    shutil.copy2(p,stream/n)
build_rpf(stream,dlc/'x64'/'map.rpf')
mp=f'{device}:/%PLATFORM%/map.rpf';typ=mp+'/dyzh3_props.ytyp'
def item(path,ft,overlay):
    return f'<Item><filename>{path}</filename><fileType>{ft}</fileType><locked value="true"/><disabled value="true"/><persistent value="true"/><overlay value="{overlay}"/></Item>'
def cs(suffix,path):
    return f'<Item><changeSetName>{name}_{suffix}</changeSetName><mapChangeSetData/><filesToInvalidate/><filesToDisable/><filesToEnable><Item>{path}</Item></filesToEnable><txdToLoad/><txdToUnload/><residentResources/><unregisterResources/><requiresLoadingScreen value="false"/></Item>'
(dlc/'content.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><CDataFileMgr__ContentsOfDataFileXml><disabledFiles/><includedXmlFiles/><includedDataFiles/><dataFiles>'+item(mp,'RPF_FILE','false')+item(typ,'DLC_ITYP_REQUEST','false')+'</dataFiles><contentChangeSets>'+cs('MOUNT',mp)+cs('ITYP',typ)+'</contentChangeSets><patchFiles/></CDataFileMgr__ContentsOfDataFileXml>',encoding='utf-8')
(dlc/'setup2.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?><SSetupData><deviceName>{device}</deviceName><datFile>content.xml</datFile><timeStamp>07/07/2019 20:05</timeStamp><nameHash>{name}</nameHash><contentChangeSets/><contentChangeSetGroups><Item><NameHash>GROUP_STARTUP</NameHash><ContentChangeSets><Item>{name}_MOUNT</Item><Item>{name}_ITYP</Item></ContentChangeSets></Item></contentChangeSetGroups><startupScript/><scriptCallstackSize value="0"/><type>EXTRACONTENT_COMPAT_PACK</type><order value="70"/><minorOrder value="0"/><isLevelPack value="false"/><dependencyPackHash/><requiredVersion/><subPackCount value="0"/></SSetupData>',encoding='utf-8')
import xml.etree.ElementTree as ET
for n in ('content.xml','setup2.xml'):ET.parse(dlc/n)
target=build/name/'dlc.rpf';target.parent.mkdir(exist_ok=True)
build_rpf(dlc,target)
for p in (target,dlc/'x64'/'map.rpf'):
    assert p.read_bytes()[:4]==b'7FPR'
    read_rpf(p.read_bytes())
with zipfile.ZipFile(build/'DYZA16-Honda-V3-Props-DLC.zip','w',zipfile.ZIP_DEFLATED) as z:
    z.write(target,f'{name}/dlc.rpf')
    z.writestr('dlclist_entry.txt',f'<Item>dlcpacks:/{name}/</Item>')
    z.writestr('README.txt','Install alongside Honda V2 and V3 display DLL. Native props are spawned by the DLL. Not tested in GTA V iOS.')
with zipfile.ZipFile(build/'DYZA16-Honda-V3-Props-DLC.zip') as z:assert z.testzip() is None
(build/'pack_report.json').write_text(json.dumps({'assets':assets,'sha256':hashlib.sha256(target.read_bytes()).hexdigest(),'game_tested':False},indent=2))
print('HONDA V3 PACK VERIFIED')
