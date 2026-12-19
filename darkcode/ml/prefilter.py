import re

_T = re.compile(r'https?://[^\s]+|(?<![\w.@])[a-z0-9-]+(?:\.[a-z0-9-]+){1,}(?:/\S*)?', re.IGNORECASE)
def force_mode(text, predicted=None):
    if _T.search(text or ''):
        return 'hack'
    return predicted
