# SPDX-License-Identifier: GPL-3.0-or-later
# Cas dérivés de GNU Findutils, Copyright (C) Free Software Foundation, Inc.
import itertools
import re
from lot import S

I, E, W, T, O, X = 'invocation expressions parcours critères sorties actions'.split()
FAMILIES = (I, E, W, T, O, X)


def inventory():
    forms = {}

    def add(name, file, offset, kind):
        if name in forms:
            raise ValueError(name)
        line = (S / file).read_text()[:offset].count('\n') + 1
        forms[name] = dict(source=f'{file}:{line}', kind=kind)

    parser = 'find/parser.c'
    p = (S / parser).read_text()
    for m in re.finditer(r'\{\s*ARG_(\w+),\s*"([^"]+)"', p):
        kind, token = m.groups()
        if token in ('!', '(', ')', ','):
            add(token, parser, m.start(), kind)
        if token == 'newerXY':
            for x, y in itertools.product('aBcm', 'aBcmt'):
                add('-newer' + x + y, parser, m.start(), kind)
        else:
            add('-' + token, parser, m.start(), kind)
    for file, pattern, prefix, kind in [
        ('find/util.c', r'(?:strn?cmp) \("(-[HLPOD-])", argv\[i\]', '', 'leading'),
        ('find/util.c', r'\{ "(\w+)",\s*Debug', '-D ', 'debug'),
        ('lib/regextype.c', r'^\s*\{ "([\w-]+)",\s+CONTEXT_', '-regextype ', 'regex'),
    ]:
        for m in re.finditer(pattern, (S / file).read_text(), re.M):
            add(prefix + m[1], file, m.start(), kind)
    file = 'find/print.c'
    s = (S / file).read_text()
    for m in re.finditer(r'strchr \("(\w+%?)", ch\)', s):
        for c in m[1]:
            add('%' + c, file, m.start(), 'format')
    for ch in 'abfnrtv\\c':
        key = "case '" + ('\\\\' if ch == '\\' else ch) + "':"
        pos = s.index(key) if ch != 'c' else s.index('KIND_STOP', s.index('insert_fprintf ('))
        add('\\' + ch, file, pos, 'escape')
    add('\\ooo', file, s.index('parse_octal_escape'), 'escape')
    for c in 'bcdflpsD':
        pos = p.index("case '" + c + "':", p.index('parse_type (const struct parser_table* entry'))
        for op in ('-type ', '-xtype '):
            add(op + c, parser, pos, 'type')
    for c in 'bcwkMG':
        add('-size ' + c, parser, p.index("case '" + c + "':", p.index('switch (suffix)')), 'unit')
    for op in ('-exec', '-execdir', '-ok', '-okdir'):
        for end in (';', '+') if op.startswith('-exec') else (';',):
            add(op + ' ' + end, parser, p.index('"' + op[1:] + '"'), 'terminator')
    doc = 'doc/find.texi'
    text = (S / doc).read_text()
    start = text.index('@item %Z')
    for ch in 'HIklpZMS@aAbhBmdwjUWyYrTXcDFx+':
        match = re.search(r'^@itemx? ' + re.escape('@@' if ch=='@' else ch) + r'$', text[start:], re.M)
        if not match:
            raise ValueError(ch)
        for tag in 'ABCT':
            add('%'+tag+ch, doc, start+match.start(), 'time')
    for token, name, key in [('implicit-root','find/ftsfind.c','char defaultpath'),
                             ('implicit-print','find/tree.c','else if (!default_prints'),
                             ('implicit-and','find/tree.c','invalid default insertion of and')]:
        add(token, name, (S / name).read_text().index(key), 'implicit')
    for level in '0123':
        add('-O'+level, 'find/util.c', (S/'find/util.c').read_text().index('process_optimisation_option ('), 'level')
    tests = [*S.glob('tests/find/*.sh'), *S.glob('find/testsuite/*/*.exp')]
    texts = {str(f.relative_to(S)): f.read_text(errors='replace') for f in sorted(tests)}
    for token, info in forms.items():
        key = token.split()[0]
        pattern = re.compile(r'(?<![\w-])' + re.escape(key) + r'(?![\w-])')
        info['upstream_mentions'] = [f for f, data in texts.items() if pattern.search(data)]
    return forms


def cases(forms):
    result = []

    def case(group, *argv, extra=(), **attrs):
        tags = set(argv).intersection(forms) | set(extra)
        tags.update('-O' for x in argv if x.startswith('-O'))
        result.append(dict(id=f'{group[0]}{len(result)+1:04}', family=group, args=argv,
                           forms=sorted(tags), **attrs))

    for name in ('find', 'gfind', 'alias', './find', '/x/find'):
        for flag in ('--help', '--version', '-help', '-version', '-invalid'):
            case(I, flag, name=name)
    for args in [(), ('t',), ('t/a', 't', 't/a'), ('absent', 't/a'), ('',), ('/',),
                 ('--', 't'), ('--', '-bad'), ('./-start',), ('-start',), ('t///',),
                 ('t/a/',), ('t/./sub/..', '-maxdepth', '0'), ('t', '-print', 't/a'),
                 ('t', '-H'), ('t', '-L'), ('t', '-P'), ('t', '-O2'), ('t', '-D', 'all'),
                 ('-D',), ('-Dall',), ('---noop',), ('-noop',), ('-cpio',), ('-ncpio',)]:
        if args == ():
            case(I, extra=['implicit-root','implicit-print'])
            continue
        if args == ('/',):
            args = ('@ABS@', '-maxdepth', '0', '-printf', '%p %H %f %h')
        case(I, *args)
    for level in ['0', '1', '2', '3', '4', '03', '65535', '65536', '9'*25, '', '-1', '+1', '2x']:
        case(I, '-O' + level, 't', '-name', 'a*', '-o', '-size', '+0', '-print')
    for d in [k[3:] for k in forms if k.startswith('-D ')] + ['wat', '', 'tree,stat', 'opt,,rates']:
        tail = ['-exec', '@HELPER@', '0', '{}', ';'] if d == 'exec' else ['-print']
        case(I, '-D', d, 't/a', '-type', 'f', *tail, extra=['-D ' + d] if '-D ' + d in forms else [])
    for raw in ('', 't/a', 't/a\0t/sub\0', '\0', 't\0\0t/a', '-start\0', 'absent\0t/a\0',
                't/a\0t/a\0', 't/new\nline\0', 't/space here\0', '!\0(\0'):
        case(I, '-files0-from', '-', stdin=raw)
        case(I, '-files0-from', '../list', listing=raw)
    for args in [(), ('t',), ('absent',), ('-', '-files0-from', '-'),
                 ('-', '-ok', '@HELPER@', '0', '{}', ';'), ('-', '-okdir', '@HELPER@', '0', '{}', ';')]:
        case(I, '-files0-from', *args)
    case(I, 't', '-files0-from', '-')
    case(I, '-files0-from', '-', '-maxdepth', '0', stdin='t\0')
    case(I, '-files0-from', '../list', '-ok', '@HELPER@', '0', '{}', ';', listing='t/a\0', same=True)
    for expr in ['( ! -true -or -false ) , -print', '-( -! -not -type c -, -type b -)',
                 '-false -a -print -o -true', '-true -or -print', '-not -false -and -print',
                 '-false -print , -true -print', '-true -o -false -a -print',
                 '( -true -o -false ) -print', '-true -false', '-true -print -true -print',
                 '-true -o -exec @HELPER@ 0 {} ;', '-false -exec @HELPER@ 0 {} ;',
                 '-false -a -quit -o -print', '!', '(', ')', '( )', '( -name a', '-true )',
                 '-o', '-and', '-a', '-or', ',', '-not', '-true -a', '-true ,', '-true -o',
                 '-true -and', '-true -or', '-true !', '-!', '-(', '-)', '-,', '-true -a -a -true']:
        case(E, 't', *expr.split())
    for op in ['-warn', '-nowarn']:
        for arg in ['-depth', '-d', '-noleaf', '-mount', '-xdev', '-ignore_readdir_race',
                    '-noignore_readdir_race', '-daystart', '-follow', '-maxdepth 1', '-mindepth 1']:
            case(W, 't', op, '-true', *arg.split(), '-print')
    for op in ['-L', '-P', '-H']:
        for path in ['t', 't/link', 't/dirlink', 't/broken', 'loop', 'self', 'deep', 'denied', 'wide']:
            case(W, op, path, '-printf', '%p %d %y %Y %l\n')
        case(W, op, 'denied', '-depth', '-print')
        case(W, op, '-P', '-L', 't/dirlink', '-print')
    for op in ['-mount', '-xdev', '-mount -xdev']:
        case(W, '-L', 'mount', *op.split(), '-maxdepth', '1', '-print')
    for arg in ['-mindepth', '-maxdepth']:
        case(W, 't', arg)
        for n in ('0', '1', '2', '3', '-1', '+1', 'x', '', '2147483647', '2147483648', '9'*28):
            case(W, 't', arg, n, '-print')
    case(W, 't', '-mindepth', '2', '-maxdepth', '1')
    case(W, 't', '-depth', '-mindepth', '1')
    case(W, 't', '-follow', '-noleaf', '-type', 'f')
    for arg in ('-readable', '-writable', '-executable', '-empty', '-nouser', '-nogroup',
                '-false', '-true'):
        case(T, 't', arg)
        case(T, 't', '!', arg, '-print0')
    for op in ('-name', '-iname', '-lname', '-ilname', '-path', '-ipath', '-wholename', '-iwholename'):
        case(T, 't', op)
        for pattern in ('a', 'A', '*', '.*', 't/*', 't/s?b/*', '*[a-z]', '[!a]*', '[', '', 'a\\*',
                        '*\n*', 'é*', '?', '*/a', 'sub', 'SUB', 'missing', '*/*', '**/b'):
            case(T, 't', '-warn', op, pattern)
    for dialect in [s.split()[1] for s in forms if s.startswith('-regextype ')] + ['help', 'bad', '']:
        for op in ('-regex', '-iregex'):
            for pattern in ('.*/a', 'T/.*', r't/\(a\|b\)', 't/(a|b)', '.*', '[', ''):
                key = '-regextype ' + dialect
                case(T, 't', '-regextype', dialect, op, pattern, extra=[key] if key in forms else [])
    for arg in ('-regex', '-iregex', '-regextype'):
        case(T, 't', arg)
    case(T, 't', '-regex', 't/a', '-o', '-regextype', 'posix-extended', '-iregex', 't/(B|C)')
    for op in ('-type', '-xtype'):
        case(T, 't', op)
        for ch in ['b','c','d','f','l','p','s','D','z','',',','f,d','f,f','f,','ff','d,,l','d,f,l,p,s']:
            key = op + ' ' + ch
            for flag in ('-L', '-P'):
                case(T, flag, 't', op, ch, extra=[key] if key in forms else [])
    for op in ('-uid', '-gid', '-inum', '-links', '-user', '-group', '-amin', '-atime',
               '-cmin', '-ctime', '-mmin', '-mtime', '-used', '-size'):
        case(T, 't', op)
        for n in ('0', '-1', '+1', '2', '0.5', '-0.5', '1e2', 'NaN', 'inf', 'bad', '', '+',
                  '4294967295', '4294967296', '18446744073709551615', '18446744073709551616'):
            case(T, 't', op, n)
    for op, value in [('-user', 'root'), ('-group', 'wheel'), ('-uid', '@UID@'), ('-gid', '@GID@'),
                      ('-inum', '@INO@'), ('-links', '2'), ('-user', '@UID@'), ('-group', '@GID@')]:
        case(T, 't', op, value)
    for suffix in 'bcwkMG':
        for n in ('0', '-1', '+1', '1', '2', '512', '513', '1073741824', '18446744073709551616'):
            case(T, 'sizes', '-size', n + suffix, extra=['-size ' + suffix])
    for name, args in [('-context', ['*', '', 'test']), ('-fstype', ['apfs', 'ext4', '']),
                       ('-perm', ['644','000','-400','/222','/000','-000','u=rw','-a+x','/a+r',
                                  '+u+x','-u+w,a+X','4000','1777','7777','888','09999','bad',''])]:
        case(T, 't', name)
        for arg in args:
            case(T, 't', name, arg)
    for name in ['-samefile', '-anewer', '-cnewer', '-newer', '-newerzz', '-newerm', '-newertt',
                 *[s for s in forms if s.startswith('-newer') and len(s) == 8]]:
        case(T, 't', name)
        for arg in (['@1610000000.000000001', '2020-01-01 UTC', 'not-a-date', ''] if name.endswith('t')
                    else ['t/a', 't/link', 'absent', 't/broken']):
            case(T, 't', name, arg)
    for op in ('-mtime', '-amin', '-atime', '-mmin', '-ctime', '-cmin'):
        case(T, 't', '-daystart', op, '0', '-o', op, '+1')
    for op in ('-print', '-print0', '-ls', '-printf', '-fls', '-fprint0', '-fprint', '-fprintf'):
        file = op.startswith('-f')
        fmt = op.endswith('printf')
        args = ['%p\\0%f\\n'] if fmt else []
        if file or fmt:
            case(O, 't', op)
        if file:
            for dest in ['../out', 't', 'absent/out']:
                case(O, 't', op, dest, *args)
            case(O, 't', '-false', op, '../out', *args)
            case(O, 't', op, '../out', *args, op, '../out', *args)
        else:
            for mode in ('pipe', 'tty', 'readonly', 'broken', 'file'):
                case(O, 't', op, *args, mode=mode)
            for loc in ('C', 'en_US.UTF-8', 'fr_FR.UTF-8'):
                case(O, 't', op, *args, mode='tty', locale=loc)
        case(O, 't', op, *(['../out'] if file else []), *args, posix=True)
    for op in ('-printf', '-fprintf'):
        dest = ['../out'] if op == '-fprintf' else []
        def fmt(text, *tags):
            case(O, 't/a', 't/link', 't/broken', 't/sub/b', op, *dest, text, extra=tags)
        for token in forms:
            if forms[token]['kind'] == 'format':
                for flags in ('', '-12.5', '#08', '+ 9'):
                    fmt('%' + flags + token[1] + ('@' if token[1] in 'ABCT' else ''), token)
            if token.startswith('\\') and token != '\\ooo':
                fmt('before' + token + 'after', token)
        for ch in 'ABCT':
            for suffix in '@+aAbBcCdDeFgGhHIjklmMnprRsStTuUVwWxXyYzZ%':
                k = '%' + ch + suffix
                fmt(k, '%' + ch, *([k] if k in forms else []))
        for octal in ('0', '1', '02', '003', '0044', '0028', '377', '400', '777'):
            fmt('\\' + octal + 'end', '\\ooo')
        for bad in ('%', '%A', '%B', '%T', '%C', '%(', '%{', '%[', '%q', '\\z', '\\', '%10.2p%%'):
            fmt(bad)
    case(O, 't/a', '-fprintf', '../out')
    case(O, 't/a', '-printf', 'hello^\\cthere', '-exec', '@HELPER@', '0', '{}', ';', '-printf', '^world\\n')
    for op in ('-exec', '-execdir', '-ok', '-okdir'):
        for end in (';', '+'):
            key = op + ' ' + end
            for code in ('0', '7'):
                for reply in (['y\n', 'no\n', '', 'Y\n'] if op.startswith('-ok') else ['']):
                    case(X, 't/a', op, '@HELPER@', code, '{}', end, '-o', '-print',
                         extra=[key] if key in forms else [], stdin=reply)
            for args in [[], ['{}', '{}'], ['p{}'], ['{}','later']]:
                case(X, 't/a', op, '@HELPER@', '0', *args, end)
            case(X, 't/a', op, '../missing', '{}', end)
        case(X, 't/a', op)
        case(X, 't/a', op, '@HELPER@', '0')
        case(X, 't/a', op, ';')
        case(X, 't/a', op, '@HELPER@', '0', '{}', ';', insecure=True)
    for op in ('-exec', '-execdir'):
        for end in ('+', ';'):
            case(X, 't', '-type', 'f', op, '@HELPER@', '0', '{}', end)
        case(X, 'wide', '-type', 'f', op, '@HELPER@', '0', '{}', '+')
        case(X, 'wide', '-type', 'f', op, '@HELPER@', '0', '{}', '+', '-quit')
        case(X, 't', '-name', 'sub', '-prune', '-o', op, '@HELPER@', '0', '{}', '+')
    for expr in ['-delete', '-type f -delete -print', '-mindepth 1 -delete', '-name a -delete',
                 '-delete -prune', '-depth -prune -delete', '-maxdepth 0 -delete', '-delete -quit',
                 '-prune', '-prune -o -print', '-quit', '-print -quit', '-name sub -prune -o -print']:
        case(X, '../scratch', *expr.split(), scratch=True)
    for flag in ('-ignore_readdir_race', '-noignore_readdir_race'):
        case(W, '../scratch', flag, '-type', 'f', '-exec', '@HELPER@', 'remove', '{}', ';',
             '-delete', '-print', scratch=True)
    case(I, '-D', 'exec', 't/a', '-exec', '@HELPER@', '0', ';', extra=['-D exec'])
    case(I, '-D', 'exec', 't/a', '-print', extra=['-D exec'])
    case(O, 'wide', '-ls', mode='tty')
    case(E, 't', '-true', '-print', extra=['implicit-and'])
    for op in ('-fls', '-fprint0', '-fprint', '-fprintf'):
        for root in ('t/a','wide'):
            fmt = ['%p\\n'] if op == '-fprintf' else []
            case(O, root, op, '../out', *fmt, limit=True)
    for op in ('-cnewer','-anewer','-newer'):
        x = {'-cnewer':'c','-anewer':'a','-newer':'m'}[op]
        case(T,'file1','file2','file3',op,'file2',timestamps=x+'m')
    for x,y in itertools.product('acm',repeat=2):
        case(T,'file1','file2','file3','-newer'+x+y,'file2',timestamps=x+y)
    for arg in ('-min', '-max'):
        case(W, 'deep', arg+'depth', '72', '-type', 'd', '-printf', r'%d %p\n')
    for feature in ('-context','-type','-xtype','-printf'):
        case(T, 't', feature, {'-context':'label','-type':'D','-xtype':'D','-printf':'%Z'}[feature],
             posix=True)
    for choice in ('-ok', '-okdir'):
        case(X, 't/a', 't/sub/b', choice, '@HELPER@', '0', '{}', ';', stdin='y\nn\n')
    for op in ('-exec', '-execdir'):
        case(X, 't/a', op, '@HELPER@', '0', 'x{}', '+', ';')
        case(X, 'wide', '-type', 'f', op, '@HELPER@', '7', '{}', '+')
    roots = ('file1','file2','file3')
    for op in ('-name','-iname','-path','-ipath','-wholename','-iwholename'):
        for pattern in ('*', 'f*2', 'file?', 'File[12]', '*[!3]', '[a-z]*', 'none', 'file3'):
            case(T, *roots, op, pattern)
    for op in ('-true','-false','-readable','-empty','-type f','-type d','-type f,d','-samefile file2',
               '-inum +1','-inum 0','-mindepth 1','-maxdepth 0'):
        case(T, *roots, *op.split())
    for unit in 'bcwkMG':
        for n in ('-1','+1','0','1'):
            case(T, *roots, '-size', n+unit, extra=['-size '+unit])
    for x,y in itertools.product('aBcm','aBcmt'):
        case(T, *roots, '-newer'+x+y, '@1610000000.000000001' if y=='t' else 'file1')
    for expr in ('-true -o -false -print', '-true -print0 , -print', '-false -print -o -print0',
                 '-not -name file1 -and -print', '( -name file1 -or -name file2 ) -a -print',
                 '-name file2 -quit -o -print', '! -name file3 -print', '-name file1 , -print'):
        case(E, *roots, *expr.split())
    for token in ('%i','%f','%p','%s','%P','%H','%y','%Y','%d','%h','%%','%A@','%C@','%B@','%T@'):
        case(O, *roots, '-printf', token+r'\0\n', extra=[token])
    # Le volume peut refuser l'octet FF comme nom. Le transmettre également
    # au parseur depuis le tube et comme argument, sans transcodage destructif.
    case(I, '-files0-from', '-', stdin='t/\udcff\0t/a\0')
    case(I, 't/\udcff', '-print')
    case(T, 't', '-name', '*\udcff')
    case(O, 't/a', '-printf', r'\377\000\200')
    case(O, 't/a', '-fprintf', '../out', r'\377\000\200')
    missing = set(forms).difference(*(r['forms'] for r in result))
    if missing:
        raise ValueError(missing)
    return result
