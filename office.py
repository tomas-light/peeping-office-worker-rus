"""Local translation memory and Steam update helper."""
import base64, hashlib, json, os, re, shutil, subprocess, sys
from pathlib import Path
from datetime import datetime
ROOT = Path(__file__).resolve().parent
DATA, BIN = ROOT/'data', ROOT/'runtime'
sys.path.insert(0, str(BIN/'lib'))
GAME = Path((ROOT/'game.txt').read_text(encoding='utf-8-sig').strip())/'PeepingHG2_Data'
BASE = DATA/'baseline.json'
MEM = DATA/'translations.json'
TSV = 'OfficeRussian.tsv'
DLL = 'Unity.Localization.dll'
HELPER = 'OfficeRussian.dll'
ORIG = '1E8F9A0C9F1DC011E1338BCED4C64D6ED8194715CA0FBF782540DD6D76055D7E'
MOD = '481D6CED6DE0538EE727E22D82FB337F7B31B7AC0499C0BEFC2625C51BF13C70'
HELP = '85B944F562EA9CDBD567FE47A8B5157CFC6541B1D7609A0ED08E1CBD56AAA74F'

def read(p):
    def unique(items):
        d = dict(items)
        if len(d)!=len(items): raise ValueError(f'Повтор ключа в {p}')
        return d
    return json.loads(p.read_text(encoding='utf-8-sig'),object_pairs_hook=unique)

def write(p,b):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix(p.suffix+'.tmp')
    tmp.write_bytes(b)
    os.replace(tmp,p)

def save(p,obj):
    write(p,(json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode())

def extract():
    import UnityPy
    path=GAME/'StreamingAssets/aa/StandaloneWindows64'
    files=list(path.glob('localization-string-tables-english*.bundle'))
    if len(files)!=1: raise ValueError(f'Ожидался один английский пакет, найдено {len(files)}')
    env=UnityPy.load(str(files[0]))
    result={}
    for o in env.objects:
        if o.type.name!='MonoBehaviour': continue
        a=o.read_typetree()
        name=a['m_Name']
        entries={str(v['m_Id']):v['m_Localized'] for v in a['m_TableData']}
        if len(entries)!=len(a['m_TableData']) or name in result: raise ValueError(name)
        result[name]=entries
    if not any(result.values()): raise ValueError('Нет строк в пакете')
    return result

def flat(data):
    return {(t,i):s for t,rows in data.items() for i,s in rows.items()}

def report(before,now,memory):
    old,new=flat(before),flat(now)
    changes=[]
    for key in sorted(old.keys()|new.keys()):
        a,b=old.get(key),new.get(key)
        if a==b: continue
        kind='Добавлено' if a is None else 'Удалено' if b is None else 'Изменено'
        changes.append(dict(status=kind,table=key[0],id=key[1],old_en=a,old_ru=memory.get(a),
                            new_en=b,new_ru=memory.get(b)))
    todo=dict.fromkeys(s for s in new.values() if s and not memory.get(s))
    save(ROOT/'report/changes.json',changes)
    save(ROOT/'report/missing.json',todo)
    print(f'Строк {len(new)}, уникальных {len(set(new.values()))}. Изменений {len(changes)}, без перевода {len(todo)}.')
    return todo

def build(now,memory):
    active=set(flat(now).values())
    pattern=r'<[^>\n]+>|\{[^}\n]+\}|\[\[\d+\]\]|\\n|\r?\n'
    enc=lambda s:base64.b64encode(s.encode())
    lines=[]
    for k,v in memory.items():
        if k not in active or not v or v==k: continue
        if re.findall(pattern,k)!=re.findall(pattern,v): raise ValueError(f'Разметка изменилась: {k[:100]}')
        lines.append(enc(k)+b'\t'+enc(v)+b'\r\n')
    if not lines: raise ValueError('Пустой перевод')
    data=b''.join(lines)
    write(ROOT/'build'/TSV,data)
    print(f'Собрано переводов: {len(lines)}')
    return data

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else None

def install(data):
    if subprocess.check_output(['powershell.exe','-NoProfile','-Command','[Diagnostics.Process]::GetProcessesByName("PeepingHG2").Length']).strip()!=b'0':
        raise RuntimeError('Сначала закройте игру.')
    dll=GAME/'Managed'/DLL
    helper=dll.with_name(HELPER)
    backup=dll.with_name(DLL+'.before-ru.bak')
    if digest(dll) not in (ORIG,MOD) or digest(helper) not in (None,HELP) or digest(backup) not in (None,ORIG):
        raise RuntimeError('Версия DLL изменилась. Нужна адаптация модуля. Файлы игры не изменены.')
    if digest(BIN/DLL)!=MOD or digest(BIN/HELPER)!=HELP: raise RuntimeError('Проверьте файлы runtime')
    if not backup.exists() and digest(dll)!=ORIG: raise RuntimeError('Не найдена исходная DLL')
    target=GAME/TSV
    different=not target.exists() or target.read_bytes()!=data
    if different and target.exists():
        write(ROOT/'backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')/TSV,target.read_bytes())
    if not backup.exists(): shutil.copyfile(dll,backup)
    if not helper.exists(): write(helper,(BIN/HELPER).read_bytes())
    if different: write(target,data)
    if digest(dll)==ORIG: write(dll,(BIN/DLL).read_bytes())
    if target.read_bytes()!=data or digest(dll)!=MOD or digest(helper)!=HELP: raise RuntimeError('Ошибка установки')
    print('Установленная версия совпадает со сборкой.')

def main(action):
    now=extract()
    memory=read(MEM)
    memory.update(read(DATA/'edits.json'))
    pending=report(read(BASE),now,memory)
    if action=='scan': return
    data=build(now,memory)
    if action=='install': install(data)
    elif action=='accept':
        if pending: raise ValueError('Сначала заполните переводы. Для сохранения оригинала укажите его же.')
        if read(BASE)!=now:
            write(ROOT/'backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')/BASE.name,BASE.read_bytes())
            save(BASE,now)
        print('Текущие оригиналы приняты за основу сравнения.')
    elif action!='build': raise ValueError(action)

if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'scan')


