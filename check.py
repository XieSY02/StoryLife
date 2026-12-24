"""Check proposed StoryLife changes against a six-column CAST index. Read only."""
import json
import re
import sys
import unicodedata
from pathlib import Path

def norm(s):
    return ''.join(unicodedata.normalize('NFKC',s).casefold().split())

def check(rows, cast):
    if not isinstance(rows,list) or not rows:
        return ['交付物应为非空 JSON 数组']
    index, names, batch, seen, errors = {}, {}, set(), set(), []
    pattern = r'(?:GI|WW)-[A-Za-z][A-Za-z0-9]*|F[0-9]{3,}'
    for line in cast.splitlines():
        cells = [v.strip() for v in line.strip().strip('|').split('|')]
        if len(cells)!=6 or not re.fullmatch(pattern,cells[0]):
            continue
        key = norm(cells[0])
        if key in index:
            errors.append('名册编号重复 '+cells[0])
        index[key] = cells[:2]
        names[(key[:2] if '-' in key else 'f',norm(cells[1]))] = cells[0]
    if not index:
        return ['无法识别六列名册']
    for i,r in enumerate(rows,1):
        def err(msg):
            errors.append(f'第{i}条 {msg}')
        if not isinstance(r,dict) or not all(isinstance(r.get(k),str) for k in ('id','name','status')):
            err('需要字符串 id、name、status')
            continue
        code,name,status = [r[k].strip() for k in ('id','name','status')]
        changes = r.get('changes')
        if not name or status not in ('新增','补档','本篇','跳过','待核'):
            err('姓名为空或状态未知')
        if not isinstance(changes,dict) or any(not k.strip() or not isinstance(v,str) or not v.strip() for k,v in changes.items()):
            err('changes 应是字段名与非空文字组成的对象')
            continue
        for key in ('sources','issues'):
            if not isinstance(r.get(key),list) or not all(isinstance(v,str) and v.strip() for v in r[key]):
                err(key+' 应为字符串数组')
        if status=='待核':
            if not r.get('issues'):
                err('待核要说明问题')
            continue
        if not r.get('sources'):
            err('缺少来源或跳过原因')
        if status=='跳过' and changes:
            err('跳过不得附带修改')
        if status!='跳过' and not changes:
            err('缺少变化内容')
        if status=='本篇' and code in ('临时角色','空缺'):
            continue
        if not re.fullmatch(pattern,code):
            err('编号格式需复核 '+code)
            continue
        key = norm(code)
        pair = (key[:2] if '-' in key else 'f',norm(name))
        if key in batch or pair in seen:
            err('批内重复 '+code)
        batch.add(key)
        seen.add(pair)
        if status=='新增':
            if key in index or pair in names:
                err('库中已有此编号或同作品同名演员，请复核 '+code)
            needed = set('可演年龄 外形特征 常见表现 参考图 原作资料 试镜动作'.split())
            if needed-changes.keys():
                err('新增缺字段 '+ '、'.join(sorted(needed-changes.keys())))
        elif key not in index or index[key]!=[code,name]:
            err('编号与名册姓名不匹配 '+code)
    return errors

if __name__=='__main__':
    if len(sys.argv)!=3:
        sys.exit('python3 check.py changes.json CAST.md')
    try:
        rows=json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
        errors=check(rows,Path(sys.argv[2]).read_text(encoding='utf-8-sig'))
    except (ValueError,OSError) as exc:
        sys.exit(str(exc))
    if errors:
        sys.exit('\n'.join(errors))
    print(f'{len(rows)} 条结构检查通过。未写入名册。请复核来源、别名与表演。')
