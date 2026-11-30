"""Cold, cross-process receipts from temporary synthetic identities only."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from test_durable import process,reader

observed={}
for mode in ['after_debit','failure','fork']:
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        if mode=='fork':
            with ThreadPoolExecutor(4) as pool:
                codes=sorted(pool.map(lambda _:process(root,mode),range(4)))
        else:
            codes=[process(root,mode)]
        entry=dict(process_exit_codes=codes,restart=process(root,'ordinary'),
                   ledger=reader(root),completed_recording_calls=(root/'calls').read_text().count('one') if (root/'calls').exists() else 0)
        assert entry['restart']==43
        observed[mode]=entry
Path(sys.argv[1]).write_text(json.dumps(observed,sort_keys=True,indent=2)+'\n')
