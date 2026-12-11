#!/usr/bin/env python3
"""raphael 4.14 fixer: path_umount() backport sits above may_mount() definition.

The KSU hook patch inserts can_umount()/path_umount() before the anchor comment
"Now umount can handle mount points as well as block devices".  On 4.14 that
anchor is *before* `static inline bool may_mount(void)`, so the inserted code
calls may_mount() before it is declared -> clang emits
  implicit declaration of function 'may_mount'  (-Werror)
and then
  static declaration of 'may_mount' follows non-static declaration (hard error)

Fix: add a file-scope forward declaration right after the last #include.
Idempotent: if the declaration is already there, nothing happens.
"""
import os
import re
import sys

path = sys.argv[1] if len(sys.argv) > 1 else 'fs/namespace.c'
if not os.path.exists(path):
    print('[!] %s not found, skipped' % path)
    sys.exit(0)

text = open(path, encoding='utf-8', errors='ignore').read()
decl = 'static inline bool may_mount(void);'

if 'may_mount' not in text:
    print('[=] no may_mount in %s, skipped' % path)
    sys.exit(0)
if decl in text:
    print('[=] forward declaration already present, skipped')
    sys.exit(0)

definition = re.search(r'^static\s+inline\s+bool\s+may_mount\s*\(\s*void\s*\)\s*$',
                       text, re.M)
if not definition:
    print('[=] may_mount() definition not found, skipped')
    sys.exit(0)

call = text.find('may_mount()')
if call == -1 or call > definition.start():
    print('[=] may_mount() is used after its definition, skipped')
    sys.exit(0)

lines = text.split('\n')
includes = [i for i, line in enumerate(lines) if line.startswith('#include')]
if not includes:
    print('[!] no #include found, cannot insert safely, skipped')
    sys.exit(0)

at = includes[-1] + 1
lines.insert(at, decl)
open(path, 'w', encoding='utf-8').write('\n'.join(lines))
print('[+] %s: inserted "%s" after line %d' % (path, decl, at))
print('    first may_mount() call offset %d, definition offset %d -> resolved'
      % (call, definition.start()))
