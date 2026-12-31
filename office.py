"""Local translation memory and Steam update helper."""
import base64, hashlib, io, json, os, re, shutil, subprocess, sys, zipfile
from pathlib import Path
from datetime import datetime
ROOT = Path(__file__).resolve().parent
DATA, BIN = ROOT/'data', ROOT/'runtime'
GAME = Path((ROOT/'game.txt').read_text(encoding='utf-8-sig').strip())/'PeepingHG2_Data'
BASE = DATA/'baseline.json'
MEM = DATA/'translations.json'
TSV = 'OfficeRussian.tsv'
DLL = 'Unity.Localization.dll'
HELPER = 'OfficeRussian.dll'
ORIG = '1E8F9A0C9F1DC011E1338BCED4C64D6ED8194715CA0FBF782540DD6D76055D7E'
MOD = '481D6CED6DE0538EE727E22D82FB337F7B31B7AC0499C0BEFC2625C51BF13C70'
FONT = 'thin_pixel-7.ttf'
FONT_HASH = '40C895C0762ECD1CEA0082CBD05C169BECBE065F6B7AE6B939162337D49F0FB8'
SCRIPT = 'Assembly-CSharp.dll'
PREVIOUS_SCRIPT_ORIG = '8CA2280F32F744F6C1E6C8EDEDC0C5D1D7407415E1E6F24EACC5F269EC3C3093'
PREVIOUS_SCRIPT_MOD = '42E21A46EE07546556554E0919C44AADA5955B8D408D07DEC5158DE814D90376'
SCRIPT_ORIG = '5E7C997A814D4CD88D9510AD019700488E6850417592B863114FEACDECF734FD'
SCRIPT_MOD = '23883CA83C601E723657261306A7E0219A90D9E9D3ADC0095E77894A567AF4D4'
# Earlier patches built from SCRIPT_ORIG can be upgraded in place.
UPGRADABLE_SCRIPTS = (
    '4550ADF7B66B92869A1B1C15F886D3AD9D39BF9A3F9066F52EE10AD278410E1D',
    '69BB5A017AF84D704D22E1BF8AA3A8DC66C19AC4630C830CD5F578AF4437DB41',
    'EF392239593A458CDD125E7E65ADA216A0731A0EC55706C375D70CC15F5DE4C4',
)
HELP = '7472B59844E782FC82E6E9BE457D947237138E138BFDDBA4069151B5E2813A72'
UPGRADABLE_HELPERS = (
    '6363F1C47FA35258355A8DAE108BE3186B13E9A61E07854CF11EA06A0649C4EE',
    '5F65F891F5AF3C26847B03B92A6A97DF17405848440C179DDF06F5BAF7EBFA61',
    'F9AC4CAF26B697EE8454C72C0CC70CFD4E8614C9E2A4A77BEC5C275F75813128',
)
THIN_HELP = 'B5B0D971384619E731E5170D705ADBCADC4ABFC3F03032973DD6BE71E128083D'
SPACING_HELP = '04A94A658706DFD1041074EA4D14BE456141F046085CF5754FC22837A5C3993A'
PREVIOUS_HELP = '85B944F562EA9CDBD567FE47A8B5157CFC6541B1D7609A0ED08E1CBD56AAA74F'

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
    try:
        import UnityPy
    except ModuleNotFoundError as error:
        raise SystemExit(f'Не найден модуль {error.name}. Установите зависимости по инструкции в CONTRIBUTING.md.') from error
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

def ensure_dialogue_patch(source):
    target=BIN/SCRIPT
    cached=digest(target)
    if cached==SCRIPT_MOD: return
    if cached not in (None,PREVIOUS_SCRIPT_MOD,*UPGRADABLE_SCRIPTS): raise RuntimeError('Проверьте runtime/Assembly-CSharp.dll')
    # Prefer the verified release DLL. A manual ZIP install has no .before-ru.bak.
    for path in (ROOT/'download'/'PeepingHG2_Data'/'Managed'/SCRIPT, GAME/'Managed'/SCRIPT):
        if not path.is_file(): continue
        data=path.read_bytes()
        if hashlib.sha256(data).hexdigest().upper()==SCRIPT_MOD:
            write(target,data)
            return
    if digest(source)!=SCRIPT_ORIG:
        raise RuntimeError('Не найден оригинал Assembly-CSharp.dll. Проверьте целостность файлов игры в Steam.')
    from tempfile import TemporaryDirectory
    with TemporaryDirectory(dir=ROOT/'build') as folder:
        output=Path(folder)/SCRIPT
        subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-ExecutionPolicy','RemoteSigned','-File',
                        ROOT/'src/patch-dialogue.ps1',source.parent,BIN/HELPER,output,
                        ROOT/'src/Mono.Cecil.dll',source],check=True)
        if digest(output)!=SCRIPT_MOD: raise RuntimeError('Ошибка сборки модуля диалогов')
        write(target,output.read_bytes())

def prepare_download(data):
    managed=GAME/'Managed'
    script=managed/SCRIPT
    script_hash=digest(script)
    if digest(managed/DLL) not in (ORIG,MOD) or script_hash not in (SCRIPT_ORIG,SCRIPT_MOD,*UPGRADABLE_SCRIPTS):
        raise RuntimeError('Словарь собран. Версия игры изменилась, папка download и архив не обновлены.')
    for name,expected in ((DLL,MOD),(HELPER,HELP),(FONT,FONT_HASH)):
        if digest(BIN/name)!=expected: raise RuntimeError(f'Проверьте runtime/{name}')
    ensure_dialogue_patch(script if script_hash==SCRIPT_ORIG else managed/(SCRIPT+'.before-ru.bak'))

    folder=ROOT/'download'
    # Only ship these files, even if the game or download folder contains other mods.
    files={
        f'PeepingHG2_Data/{TSV}': data,
        f'PeepingHG2_Data/{FONT}': (BIN/FONT).read_bytes(),
        **{f'PeepingHG2_Data/Managed/{name}': (BIN/name).read_bytes() for name in (SCRIPT,DLL,HELPER)},
        'LICENSE.txt': (ROOT/'LICENSE').read_text(encoding='utf-8').encode('utf-8'),
        'thin_pixel-7.txt': (BIN/'thin_pixel-7.txt').read_bytes(),
    }
    archive=io.BytesIO()
    with zipfile.ZipFile(archive,'w') as package:
        for name,content in files.items():
            # Fixed ZIP metadata makes repeated builds byte-identical.
            package.writestr(zipfile.ZipInfo(name),content,compress_type=zipfile.ZIP_DEFLATED)
    outputs={folder/name:content for name,content in files.items()}
    release=ROOT/'build'/'Peeping-Office-Worker-RU.zip'
    outputs[release]=archive.getvalue()
    for path,content in outputs.items():
        if not path.exists() or path.read_bytes()!=content:
            write(path,content)
            print(f'Обновлён {path.relative_to(ROOT)}')
    print('Файлы для игроков готовы в папке download.')
    print(f'Архив для GitHub Releases: {release}')

def check_backup(library,backup,expected,*previous):
    saved=digest(backup)
    if saved not in (None,expected,*previous):
        action='Перенесите эту копию в отдельную папку и повторите установку.'
        if digest(library)!=expected:
            action='Сначала проверьте целостность файлов игры в Steam. '+action
        raise RuntimeError(f'Резервная копия «{backup}» не прошла проверку. {action}')
    return saved

def install(data):
    if subprocess.check_output(['powershell.exe','-NoProfile','-Command','[Diagnostics.Process]::GetProcessesByName("PeepingHG2").Length']).strip()!=b'0':
        raise RuntimeError('Сначала закройте игру.')
    dll=GAME/'Managed'/DLL
    helper=dll.with_name(HELPER)
    backup=dll.with_name(DLL+'.before-ru.bak')
    if digest(dll) not in (ORIG,MOD) or digest(helper) not in (None,HELP,*UPGRADABLE_HELPERS,PREVIOUS_HELP,SPACING_HELP,THIN_HELP):
        raise RuntimeError('Версия DLL изменилась. Нужна адаптация модуля. Файлы игры не изменены.')
    if digest(BIN/DLL)!=MOD or digest(BIN/HELPER)!=HELP: raise RuntimeError('Проверьте файлы runtime')
    if check_backup(dll,backup,ORIG) is None and digest(dll)!=ORIG:
        raise RuntimeError('Нет оригинала Unity.Localization.dll. Проверьте целостность файлов игры в Steam и повторите установку.')
    if digest(BIN/FONT)!=FONT_HASH or digest(GAME/FONT) not in (None,FONT_HASH):
        raise RuntimeError('Проверьте файл Thin Pixel-7')
    script=dll.with_name(SCRIPT)
    original=script.with_name(SCRIPT+'.before-ru.bak')
    if digest(script) not in (SCRIPT_ORIG,SCRIPT_MOD,*UPGRADABLE_SCRIPTS):
        raise RuntimeError('Версия Assembly-CSharp.dll изменилась. Нужна адаптация модуля диалогов.')
    saved=check_backup(script,original,SCRIPT_ORIG,PREVIOUS_SCRIPT_ORIG)
    if saved!=SCRIPT_ORIG and digest(script)!=SCRIPT_ORIG:
        raise RuntimeError('Нет оригинала Assembly-CSharp.dll. Проверьте целостность файлов игры в Steam и повторите установку.')
    ensure_dialogue_patch(original if saved==SCRIPT_ORIG else script)
    target=GAME/TSV
    different=not target.exists() or target.read_bytes()!=data
    if different and target.exists():
        write(ROOT/'backups'/datetime.now().strftime('%Y%m%d-%H%M%S-%f')/TSV,target.read_bytes())
    if saved==PREVIOUS_SCRIPT_ORIG:
        archive=ROOT/'backups'/saved/SCRIPT
        if not archive.exists(): write(archive,original.read_bytes())
        if digest(archive)!=saved: raise RuntimeError('Invalid Assembly-CSharp.dll archive')
    if saved!=SCRIPT_ORIG: write(original,script.read_bytes())
    if digest(original)!=SCRIPT_ORIG: raise RuntimeError('Не удалось сохранить оригинал Assembly-CSharp.dll')
    if not backup.exists(): shutil.copyfile(dll,backup)
    if not (GAME/FONT).exists(): write(GAME/FONT,(BIN/FONT).read_bytes())
    if digest(GAME/FONT)!=FONT_HASH: raise RuntimeError('Ошибка установки Thin Pixel-7')
    if digest(helper)!=HELP: write(helper,(BIN/HELPER).read_bytes())
    if different: write(target,data)
    if digest(dll)==ORIG: write(dll,(BIN/DLL).read_bytes())
    if digest(script)!=SCRIPT_MOD: write(script,(BIN/SCRIPT).read_bytes())
    if digest(script)!=SCRIPT_MOD or target.read_bytes()!=data or digest(dll)!=MOD or digest(helper)!=HELP: raise RuntimeError('Ошибка установки')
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
    elif action=='build':
        if pending: print('Словарь собран. В переводе есть пропуски, папка download и архив не обновлены.')
        else: prepare_download(data)
    else: raise ValueError(action)

if __name__=='__main__': main(sys.argv[1] if len(sys.argv)>1 else 'scan')


