"""Extract aggregate sentence preferences from a local English manuscript."""
from pathlib import Path
import json
import re
import sys

def profile(sentences):
    lengths = [len(sentence.split()) for sentence in sentences]
    n = len(lengths)
    return dict(n=n, mean_words=round(sum(lengths)/n, 1),
                we_start=sum(bool(re.match(r'We\b', s)) for s in sentences),
                modal=sum(bool(re.search(r'\b(may|might|can|could|would|should)\b', s)) for s in sentences))

text = ''
for file in sys.argv[1:]:
    path = Path(file)
    if path.suffix.lower() == '.pdf':
        from pypdf import PdfReader
        raw = '\n'.join(p.extract_text() or '' for p in PdfReader(path).pages)
    else:
        raw = path.read_text(encoding='utf8')
    raw = re.split(r'(?im)^\s*references\s*$', raw)[0]
    text += '\n' + re.sub(r'-\s*\n(?=[a-z])', '', raw)
sentences = [s for s in re.split(r'(?<=[.!?])\s+(?=[A-Z])', ' '.join(text.split()))
             if 8 <= len(s.split()) <= 45 and not re.search(r'(\d|Fig\.|TABLE|\[|https?:)', s)]
if len(sentences) < 20:
    sys.exit('Too few usable English sentences. Supply more prose.')
print(json.dumps({'fit':profile([s for i,s in enumerate(sentences) if i%4]),
                  'check':profile(sentences[::4])},indent=2))
