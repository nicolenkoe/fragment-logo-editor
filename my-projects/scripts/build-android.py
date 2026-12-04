#!/usr/bin/env python3
"""Build from the checked-in source. Never generate a replacement signing key."""
from pathlib import Path
import argparse,os,subprocess,zipfile,hashlib,json,re
parser=argparse.ArgumentParser();parser.add_argument('--variant',choices=['original','recovery'],default='original');parser.add_argument('--sdk-root',required=True);parser.add_argument('--ecj',required=True);parser.add_argument('--output',required=True);parser.add_argument('--keystore');parser.add_argument('--alias',default='hub');args=parser.parse_args()
root=Path(__file__).resolve().parents[1];source=root/('android-recovery' if args.variant=='recovery' else 'android');prefix='my-projects-recovery-' if args.variant=='recovery' else 'my-projects-';sdk=Path(args.sdk_root);bt=sdk/'build-tools/35.0.0' if (sdk/'build-tools/35.0.0').exists() else sdk/'android-15';android=sdk/'platforms/android-35/android.jar' if (sdk/'platforms/android-35/android.jar').exists() else sdk/'android-35/android.jar';out=Path(args.output).resolve();out.mkdir(parents=True,exist_ok=True);classes=out/'classes';dex=out/'dex';classes.mkdir(exist_ok=True);dex.mkdir(exist_ok=True)
def run(*items):subprocess.run([str(x) for x in items],check=True)
run('java','-jar',args.ecj,'-8','-nowarn','-proc:none','-classpath',android,'-d',classes,*sorted((source/'src/com/nicolenkoe/hub').glob('*.java')))
run(bt/'aapt2','compile','--dir',source/'res','-o',out/'resources.zip')
run(bt/'aapt2','link','-o',out/'base.apk','--manifest',source/'AndroidManifest.xml','-I',android,out/'resources.zip')
with zipfile.ZipFile(out/'classes.jar','w') as archive:
 for f in classes.rglob('*.class'):archive.write(f,str(f.relative_to(classes)))
run('java','-cp',bt/'lib/d8.jar','com.android.tools.r8.D8','--release','--min-api','26','--lib',android,'--output',dex,out/'classes.jar')
with zipfile.ZipFile(out/'base.apk','a') as archive:archive.write(dex/'classes.dex','classes.dex')
version=re.search(r'versionName="([^"]+)"',(source/'AndroidManifest.xml').read_text()).group(1)
unsigned=out/(prefix+version+'-unsigned.apk');run(bt/'zipalign','-p','-f','4',out/'base.apk',unsigned)
report={'variant':args.variant,'packageName':re.search(r'package="([^"]+)"',(source/'AndroidManifest.xml').read_text()).group(1),'version':version,'unsigned':str(unsigned),'signed':False,'publicationBlocked':'original signing key required'}
if args.keystore:
 if not os.environ.get('HUB_KEYSTORE_PASSWORD'):raise SystemExit('Set HUB_KEYSTORE_PASSWORD; never write it into source')
 signed=out/(prefix+version+'.apk');run('java','-jar',bt/'lib/apksigner.jar','sign','--ks',args.keystore,'--ks-key-alias',args.alias,'--ks-pass','env:HUB_KEYSTORE_PASSWORD','--out',signed,unsigned)
 result=subprocess.check_output(['java','-jar',str(bt/'lib/apksigner.jar'),'verify','--print-certs',str(signed)],text=True)
 expected=json.loads((root/'recovery-certificate.json').read_text())['sha256'] if args.variant=='recovery' else '62acbeea2a4cef8bf11cec848b81038c76d4778a7e55192c1cbc694afa83f86c'
 if expected not in result:raise SystemExit('Wrong signing certificate. Do not publish this APK.')
 report.update(signed=True,apk=str(signed),sha256=hashlib.sha256(signed.read_bytes()).hexdigest(),sizeBytes=signed.stat().st_size,publicationBlocked=None)
(out/'build-status.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report))
