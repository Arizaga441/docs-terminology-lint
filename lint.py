#!/usr/bin/env python3
"""Check explicit literal terminology rules against supported Markdown prose spans."""
import argparse
from collections import Counter
import json
from html import escape
from pathlib import Path
import re
from sources import dump,load

FENCE=re.compile(r'^ {0,3}(`{3,}|~{3,})(.*)$')


def load_glossary(path):
    rules=json.loads(Path(path).read_text(encoding='utf-8'))
    if not isinstance(rules,list) or not 1<=len(rules)<=30:raise ValueError('Use1to30 glossary rules')
    seen=set()
    for rule in rules:
        if rule.get('kind') not in {'forbidden','case'}:raise ValueError('rule kind must be forbidden or case')
        for key in ('id','term','preferred'):
            if not isinstance(rule.get(key),str) or not rule[key].strip() or len(rule[key])>150 or '\n' in rule[key] or '\r' in rule[key]:raise ValueError('Rule strings must be nonempty single-line text<=150characters')
        if rule['id'] in seen:raise ValueError('Rule IDs must be distinct')
        seen.add(rule['id'])
        if rule['kind']=='case' and rule['preferred']!=rule['term']:raise ValueError('case rule term is the canonical preferred spelling')
    return rules


def mask_inline(line):
    chars=list(line);runs=list(re.finditer(r'`+',line));index=0
    while index<len(runs):
        opening=runs[index];closing=next((n for n in range(index+1,len(runs)) if len(runs[n].group())==len(opening.group())),None)
        if closing is None:index+=1;continue
        for position in range(opening.start(),runs[closing].end()):
            if chars[position] not in '\r\n':chars[position]=' '
        index=closing+1
    return ''.join(chars)


def scan(text,rules):
    findings=[];issues=[];marker=None;opening_line=None;skipped_lines=0
    for number,line in enumerate(text.splitlines(keepends=True),1):
        body=line.rstrip('\r\n')
        if marker is not None:
            skipped_lines+=1
            if re.fullmatch(r' {0,3}'+re.escape(marker[0])+'{'+str(len(marker))+r',}[ \t]*',body):marker=None
            continue
        fence=FENCE.match(body)
        if fence and not (fence.group(1)[0]=='`' and '`' in fence.group(2)):
            marker=fence.group(1);opening_line=number;skipped_lines+=1;continue
        masked=mask_inline(line)
        for rule in rules:
            pattern=re.compile(r'(?<!\w)'+re.escape(rule['term'])+r'(?!\w)',re.IGNORECASE)
            for match in pattern.finditer(masked):
                if rule['kind']=='case' and match.group()==rule['preferred']:continue
                findings.append({'line':number,'column':match.start()+1,'end_column':match.end(),
                    'rule':rule['id'],'kind':rule['kind'],'observed':line[match.start():match.end()],
                    'preferred':rule['preferred'],'context':body[max(0,match.start()-50):min(len(body),match.end()+70)]})
                if len(findings)>1000:raise ValueError('Finding count exceeds1000; narrow the input or glossary')
    if marker is not None:issues.append({'reason':'unclosed_fence','opening_line':opening_line})
    return findings,issues,skipped_lines


def run(manifest,glossary,out):
    mode,pages=load(manifest,'markdown');rules=load_glossary(glossary);records=[];gaps=[];ledger=[]
    for source,text in pages:
        if text is None:gaps.append(dict(source,reason=source.get('reason','missing_content')));ledger.append(dict(source,scan_status='not_checked'));continue
        findings,issues,skipped=scan(text,rules)
        records += [dict(source,**finding) for finding in findings]
        gaps += [dict(source,**issue) for issue in issues]
        ledger.append(dict(source,scan_status='review' if issues else 'checked',findings=len(findings),fenced_lines_skipped=skipped))
    summary=dict(mode=mode,findings=len(records),review_records=len(gaps),page_states=dict(Counter(row['scan_status'] for row in ledger)))
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    dump(out/'report.json',dict(summary=summary,findings=records,review=gaps,pages=ledger,
        scope='Literal whole-word rules; top-level fences and balanced same-line backtick spans only. No automatic rewriting or complete Markdown interpretation.'))
    (out/'report.md').write_text('# Documentation terminology findings\n\nMode: '+mode+'. Findings: '+str(len(records))+'. Review records: '+str(len(gaps))+'.\n\n'
        +'| Observation | Line | Column | Rule | Kind |\n|---|---|---|---|---|\n'
        +''.join(f"| {r['observation']} | {r['line']} | {r['column']} | {escape(r['rule']).replace('|','&#124;')} | {r['kind']} |\n" for r in records)
        +'\nInspect report.json for literal observed text, proposed terms, source URLs and unclosed-fence notes. Suggestions require editorial judgment.\n',encoding='utf-8')
    return summary


def main():
    parser=argparse.ArgumentParser(description=__doc__);sub=parser.add_subparsers(dest='command',required=True)
    for name in ('demo','check'):
        p=sub.add_parser(name);p.add_argument('--out',type=Path,required=True)
        if name=='check':p.add_argument('--manifest',type=Path,required=True);p.add_argument('--glossary',type=Path,required=True)
    args=parser.parse_args();root=Path(__file__).parent
    try:summary=run(root/'fixtures/pages.json' if args.command=='demo' else args.manifest,root/'glossary.json' if args.command=='demo' else args.glossary,args.out)
    except (OSError,ValueError,KeyError,TypeError) as error:parser.exit(1,str(error)+'\n')
    print(json.dumps(summary));print('Report: '+str(args.out/'report.md'))
    return 0 if args.command=='demo' else (2 if summary['findings'] or summary['review_records'] else 0)
if __name__=='__main__':raise SystemExit(main())
