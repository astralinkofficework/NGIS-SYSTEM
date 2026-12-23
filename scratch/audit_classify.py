import json, re
hits=json.load(open('scratch/audit_hits.json'))

CATS = {
 'Filter/Tab Chips': r'filter|tab|chip|segment|pill|category|cat-|cohort|select|dropdown|dd-trigger|switcher|segmented|seg-|nav-pill|quick|lead|sort',
 'Inputs/Search Bars': r'search|input|select|field|form-control|textarea|combobox|kbd|shortcut',
 'Icon/Action Buttons': r'icon-btn|action-btn|ctrl-btn|hamburger|toolbar|btn-icon|icon-only|action-icon|htb-ctrl|quick-action|tool-btn|circle-btn',
 'Badges/Kbd Pills': r'badge|kbd|pill|tag|count|meta|status',
 'Profile/Menu Triggers': r'profile|avatar|user-chip|account|menu-trigger|trigger|chip',
}

def classify(sel):
    s=sel.lower()
    matched=[]
    for cat,pat in CATS.items():
        if re.search(pat,s): matched.append(cat)
    return matched

for cat in CATS:
    rows=[h for h in hits if cat in classify(h[1])]
    print(f"\n===== {cat} ({len(rows)}) =====")
    # group by file
    from collections import defaultdict
    byf=defaultdict(list)
    for f,sel,bg,rd in rows: byf[f].append((sel,bg,rd))
    for f in sorted(byf):
        print(f"  -- {f} ({len(byf[f])})")
        for sel,bg,rd in byf[f][:8]:
            print(f"     {sel}  | bg:{bg} | r:{rd}")
        if len(byf[f])>8: print(f"     ... +{len(byf[f])-8} more")
