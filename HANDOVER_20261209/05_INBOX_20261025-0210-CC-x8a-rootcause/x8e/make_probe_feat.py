import io

src = io.open("../info_probe/info_probe.py", encoding="utf-8").read()


def rep(old, new):
    global src
    assert src.count(old) == 1, old[:60]
    src = src.replace(old, new)


rep('"""CC 2026-10-26: answer-relevant information read-out (PREREG-INFO-PROBE-20261026).',
    '"""info_probe_feat.py = info_probe.py (43079ad8...) + one input form: --set tag=FEAT:<file> reads precomputed\nmean/std features written by feat_extract.py (PREREG-X8E-20261026). Everything else (labels, cuts, prep, read-out, bootstrap) is unchanged.\nCC 2026-10-26: answer-relevant information read-out (PREREG-INFO-PROBE-20261026).')
rep("""        if spec_s == 'BOW':
            sets[tag] = None
            continue""", """        if spec_s == 'BOW':
            sets[tag] = None
            continue
        if spec_s.startswith('FEAT:'):
            sets[tag] = ['FEAT', spec_s[5:]]
            inputs['feat:' + tag] = spec_s[5:]
            continue""")
rep("""        if parts is None:
            Xtr, Xdev = bow_features(recs, tr_all, tr_all), bow_features(recs, tr_all, dev_ids)""", """        if parts is None:
            Xtr, Xdev = bow_features(recs, tr_all, tr_all), bow_features(recs, tr_all, dev_ids)
        elif parts[0] == 'FEAT':
            fd = torch.load(parts[1], map_location='cpu', weights_only=False)
            itr = {q: i for i, q in enumerate(fd['train']['ids'])}; idv = {q: i for i, q in enumerate(fd['dev']['ids'])}
            Xtr = fd['train']['feat'][[itr[q] for q in tr_ids]].double(); Xdev = fd['dev']['feat'][[idv[q] for q in dev_ids]].double()""")
rep("""        tr_ids = read_order(parts[2]) if parts and len(parts) > 2 else tr_all""",
    """        tr_ids = read_order(parts[2]) if parts and parts[0] != 'FEAT' and len(parts) > 2 else tr_all""")
io.open("info_probe_feat.py", "w", encoding="utf-8", newline="\n").write(src)
print("written")
