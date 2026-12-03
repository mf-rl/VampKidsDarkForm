"""Dump class/function names + string constants of a Sims4 .pyc inside a zip. Run with py -3.7.
   py -3.7 tools/pycdump.py <zip> <member> [--dis]"""
import sys, zipfile, marshal, dis, types
z = zipfile.ZipFile(sys.argv[1]); d = z.read(sys.argv[2])
code = marshal.loads(d[16:])
def walk(c, ind=0):
    print(' ' * ind + 'CODE %s args=%s' % (c.co_name, c.co_varnames[:c.co_argcount]))
    if '--dis' in sys.argv and ind > 0:
        dis.dis(c)
    else:
        print(' ' * ind + '  names:', ' '.join(c.co_names))
        print(' ' * ind + '  strs :', [k for k in c.co_consts if isinstance(k, str)][:40])
    for k in c.co_consts:
        if isinstance(k, types.CodeType): walk(k, ind + 2)
walk(code)
