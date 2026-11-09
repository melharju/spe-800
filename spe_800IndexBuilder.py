"""Regenerate this project's simple LaTeX indexes without native TeX Live launchers.

Accept only the grammar emitted by this document. Fail on unsupported constructs
instead of silently discarding entries. Sources remain authoritative.
"""
from pathlib import Path
import re,json

def groups(line,command):
    prefix='\\'+command
    if not line.startswith(prefix):raise ValueError('Unsupported index line: '+line)
    result=[];i=len(prefix)
    while i<len(line):
        if line[i].isspace():i+=1;continue
        if line[i]!='{':raise ValueError(line)
        start=i+1;depth=1;i+=1
        while i<len(line) and depth:
            if line[i]=='{' and (i==0 or line[i-1]!='\\'):depth+=1
            elif line[i]=='}' and (i==0 or line[i-1]!='\\'):depth-=1
            i+=1
        if depth:raise ValueError(line)
        result.append(line[start:i-1])
    if len(result)!=2:raise ValueError(line)
    return result

def roman(text):
    vals={'i':1,'v':5,'x':10,'l':50,'c':100,'d':500,'m':1000}
    nums=[vals[x] for x in text.lower()]
    return sum(-v if i+1<len(nums) and v<nums[i+1] else v for i,v in enumerate(nums))

def pagekey(s):
    if s.isdecimal():return (1,int(s))
    if re.fullmatch('[ivxlcdm]+',s,re.I):return (0,roman(s))
    raise ValueError('Unsupported page number: '+s)

def pages(values):return sorted(set(values),key=pagekey)

def build(root):
    root=Path(root);base=root/'spe_800Manual';stats={}
    entries={};count=0
    for line in base.with_suffix('.idx').read_text(encoding='utf-8').splitlines():
        if not line.strip():continue
        term,page=groups(line,'indexentry')
        if not term.endswith('|hyperpage'):raise ValueError(term)
        term=term[:-len('|hyperpage')]
        if any(x in term for x in ['@','"','|','\\']):raise ValueError('Unsupported term: '+term)
        parts=tuple(term.split('!'))
        if len(parts)>3:raise ValueError(term)
        entries.setdefault(parts,[]).append(page);count+=1
    tree={}
    for parts,values in entries.items():
        node=tree
        for part in parts:node=node.setdefault(part,{'pages':[],'children':{}})['children']
        node=tree
        for part in parts:
            item=node[part];node=item['children']
        item['pages'].extend(values)
    lines=[r'\begin{theindex}']
    def walk(nodes,depth=0):
        lastgroup=None
        for name,item in sorted(nodes.items(),key=lambda x:(x[0].casefold(),x[0])):
            group=name[0].upper()
            if depth==0 and lastgroup is not None and group!=lastgroup:lines.append(r'\indexspace')
            lastgroup=group
            refs=', '.join(r'\hyperpage{'+x+'}' for x in pages(item['pages']))
            cmd=['item','subitem','subsubitem'][depth]
            lines.append('\\'+cmd+' '+name+(', '+refs if refs else ''))
            walk(item['children'],depth+1)
    walk(tree);lines.append(r'\end{theindex}')
    base.with_suffix('.ind').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    stats['index']={'input_entries':count,'unique_entries':len(entries)}
    for src,dst in [('glo','gls'),('acn','acr')]:
        terms={};count=0
        for line in base.with_suffix('.'+src).read_text(encoding='utf-8').splitlines():
            if not line.strip():continue
            term,page=groups(line,'glossaryentry')
            match=re.fullmatch(r'(.+?)\?\\glossentry\{([^}]+)\}\|setentrycounter\[\]\{page\}"\\glsnumberformat',term)
            if not match:raise ValueError('Unsupported glossary entry: '+term)
            name,key=match.groups();name=name.replace('"\\&','&')
            if any(x in name for x in ['?','!','|','"']):raise ValueError(name)
            if key not in terms:terms[key]={'name':name,'pages':[]}
            terms[key]['pages'].append(page);count+=1
        lines=[r'\glossarysection[\glossarytoctitle]{\glossarytitle}\glossarypreamble',r'\begin{theglossary}\glossaryheader']
        lastgroup=None
        for key,item in sorted(terms.items(),key=lambda x:x[1]['name'].casefold()):
            group=item['name'][0].upper()
            if lastgroup!=group:
                if lastgroup is not None:lines.append(r'\glsgroupskip')
                lines.append(r'\glsgroupheading{'+group+r'}\relax \glsresetentrylist')
            lastgroup=group
            refs=r'\delimN '.join(r'\setentrycounter[]{page}\glsnumberformat{'+x+'}' for x in pages(item['pages']))
            lines.append(r'\glossentry{'+key+r'}{\glossaryentrynumbers{\relax '+refs+'}}')
        lines.append(r'\end{theglossary}\glossarypostamble')
        base.with_suffix('.'+dst).write_text('\n'.join(lines)+'\n',encoding='utf-8')
        stats[src]={'input_entries':count,'unique_entries':len(terms)}
    return stats

if __name__=='__main__':
    import sys
    print(json.dumps(build(sys.argv[1]),indent=2))
