"""Encrypted SQLite storage and verified snapshots. Never replace a live database."""
import argparse
import logging
import os
from pathlib import Path
import secrets
import threading
import time
from contextlib import closing

import sqlcipher3 as sql

ROOT = Path(__file__).resolve().parent
LOG = logging.getLogger('tusa.vault')


def key_path(test=False):
    default = Path.home()/'.tusa-keys'/('test.key' if test else 'site.key')
    return Path(os.getenv('TUSA_TEST_KEY_FILE' if test else 'TUSA_KEY_FILE', default)).expanduser().resolve()


def key_for(path, *, create=False):
    path = Path(path)
    if create and not path.exists():
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'wb') as f:
            f.write(secrets.token_bytes(32))
            f.flush()
            os.fsync(f.fileno())
    if not path.is_file() or path.stat().st_size != 32:
        raise RuntimeError('Нужен оригинальный 32-байтный ключ базы. Проверьте путь к ключу.')
    if os.name == 'posix' and path.stat().st_mode & 0o077:
        raise RuntimeError('Ограничьте доступ к файлу ключа: chmod 600')
    return path.read_bytes()


def connect(path, key, *, readonly=False):
    path = Path(path)
    if not readonly and not path.exists():
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
    conn = sql.connect(path.resolve().as_uri()+'?mode='+('ro' if readonly else 'rw'), uri=True, timeout=10)
    try:
        if not conn.execute('PRAGMA cipher_version').fetchone():
            raise RuntimeError('SQLCipher недоступен')
        if key is not None:
            if len(key) != 32:
                raise ValueError('Неверная длина ключа')
            conn.set_key("x'"+key.hex()+"'")
        conn.execute('PRAGMA temp_store=MEMORY')
        conn.execute('PRAGMA foreign_keys=ON')
        conn.execute('SELECT count(*) FROM sqlite_master').fetchone()
        conn.row_factory = sql.Row
        return conn
    except Exception:
        conn.close()
        raise


def check(conn):
    if conn.execute('PRAGMA integrity_check').fetchone()[0] != 'ok':
        raise ValueError('Повреждена база')
    if conn.execute('PRAGMA cipher_integrity_check').fetchone():
        raise ValueError('Нарушена целостность шифротекста')
    if conn.execute('PRAGMA foreign_key_check').fetchone():
        raise ValueError('Нарушены связи в базе')
    required={'users','events','orders','bookings','devices','chat'}
    if not required.issubset({r[0] for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}):
        raise ValueError('Ожидается совместимая база TUSA с таблицами пользователей, событий, билетов и чатов')


def snapshot(source, target, key, *, migrate=False, restore=False):
    """SQLite online backup makes a consistent copy including committed WAL pages."""
    target=Path(target)
    target.parent.mkdir(parents=True, mode=0o700, exist_ok=True)
    if target.exists():
        raise FileExistsError('Выберите новый файл, перезапись запрещена')
    temp=target.with_name('.'+target.name+'.'+secrets.token_hex(8))
    try:
        with closing(connect(source, None if migrate else key, readonly=True)) as src:
            if migrate:
                check(src)
            with closing(connect(temp,key)) as dst:
                if migrate:
                    dst.execute("ATTACH DATABASE ? AS legacy KEY ''",(Path(source).resolve().as_uri()+'?mode=ro',))
                    dst.execute("SELECT sqlcipher_export('main','legacy')").fetchall()
                    dst.execute("DETACH DATABASE legacy")
                    dst.execute('UPDATE users SET hidden=1')
                else:
                    src.backup(dst,pages=128)
                if migrate or restore:
                    dst.execute('UPDATE users SET version=version+1')
                    dst.execute('UPDATE devices SET closed=1')
                    dst.execute('DELETE FROM enrollment')
                    dst.execute('DELETE FROM mailcodes')
                    dst.commit()
        with temp.open('rb') as f:
            if f.read(16)==b'SQLite format 3\0':
                raise RuntimeError('Копия не зашифрована')
        with closing(connect(temp,key,readonly=True)) as reopened:
            check(reopened)
        os.link(temp,target)  # exclusive publish, on the same filesystem
    finally:
        temp.unlink(missing_ok=True)


def backup_dir(database):
    folder=Path(os.environ.get('TUSA_BACKUP_DIR',Path(database).parent/'backups'))
    return folder/Path(database).stem


def automatic(database,key):
    folder=backup_dir(database)
    copies=sorted(folder.glob('daily-????????T??????-????????.tusabak'))
    if copies and 0 <= time.time()-copies[-1].stat().st_mtime < 86400:
        with closing(connect(copies[-1],key,readonly=True)) as existing:
            check(existing)
        return
    name=time.strftime('daily-%Y%m%dT%H%M%S-',time.gmtime())+secrets.token_hex(4)+'.tusabak'
    snapshot(database,folder/name,key)
    for previous in copies[:-6]:
        previous.unlink()


def schedule(cfg):
    def run():
        while True:
            try:
                automatic(cfg['DATABASE'],cfg['DB_KEY'])
                cfg['BACKUP_ERROR']=False
            except Exception:
                cfg['BACKUP_ERROR']=True
                LOG.exception('Не удалось проверить резервную копию')
            time.sleep(3600)
    threading.Thread(target=run,name='tusa-backup',daemon=True).start()


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['backup','restore','migrate','check'])
    parser.add_argument('source',type=Path)
    parser.add_argument('target',type=Path,nargs='?')
    parser.add_argument('--test',action='store_true')
    args=parser.parse_args()
    migrate=args.action=='migrate'
    key=key_for(key_path(args.test),create=migrate)
    if args.action=='check':
        with closing(connect(args.source,key,readonly=True)) as src:
            check(src)
    else:
        if not args.target:
            parser.error('Укажите новый файл назначения')
        snapshot(args.source,args.target,key,migrate=migrate,restore=args.action=='restore')
    print('Проверка пройдена')


if __name__=='__main__':
    main()
