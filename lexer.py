import re

TOKEN_SPECIFICATION = [
    ('FETCH', r"FETCH\s+(\*|[A-Za-z_][A-Za-z0-9_]*(?:\s*,\s*[A-Za-z_][A-Za-z0-9_]*)*)(?:\s+WHERE\s+[^;]+)?\s*;?"),
    ('SAVE', r"SAVE\s+'[^']+';"),

    ('DROP', r"DROP\s+'[^']+';"),
    ('RENAME', r"RENAME\s+'[^']+'\s+TO\s+'[^']+';"),
    ('HEAD', r"HEAD(?:\s+\d+)?\s*;"),
    ('TAIL', r"TAIL(?:\s+\d+)?\s*;"),
    ('SORT', r"SORT\s+'[^']+'\s*(ASC|DESC)?\s*;"),
    ('SAMPLE', r"SAMPLE\s+\d+\s*;"),

    ('DROPNA', r"DROPNA\s*;"),
    ('FILLNA', r"FILLNA\s+'[^']+'\s+WITH\s+'[^']+';"),
    ('DROP_DUPLICATES', r"DROP_DUPLICATES\s*;"),

    ('DESCRIBE', r"DESCRIBE\s*;"),
    ('INFO', r"INFO\s*;"),
    ('SHAPE', r"SHAPE\s*;"),
    ('COLUMNS', r"COLUMNS\s*;"),
    ('ISNULL', r"ISNULL\s*;"),
    ('NOTNULL', r"NOTNULL\s*;"),
    ('VALUE_COUNTS', r"VALUE_COUNTS\s+'[^']+';"),

    ('FILTER', r"FILTER\s+'[^']+';"),

    ('REPLACE', r"REPLACE\s+'[^']+'\s+WITH\s+'[^']+'\s+IN\s+'[^']+';"),
    ('STRIP', r"STRIP\s+'[^']+';"),
    ('LOWER', r"LOWER\s+'[^']+';"),
    ('UPPER', r"UPPER\s+'[^']+';"),
    ('CONCAT', r"CONCAT\s+'[^']+'\s+AND\s+'[^']+'\s+AS\s+'[^']+';"),

    ('SUM', r"SUM\s+'[^']+';"),
    ('MEAN', r"MEAN\s+'[^']+';"),
    ('MIN', r"MIN\s+'[^']+';"),
    ('MAX', r"MAX\s+'[^']+';"),
    ('COUNT', r"COUNT\s+'[^']+';"),
    ('GROUPBY', r"GROUPBY\s+'[^']+'\s+AGG\s+'[^']+';"),

    ('SKIP', r'[ \t\r\n]+'),
    ('SEMICOLON', r';'),
    ('MISMATCH', r'.'),
]

TOKENS = [(name, re.compile(pattern)) for name, pattern in TOKEN_SPECIFICATION]


class Lexer:
    def __init__(self, text: str):
        self.text = text

    def tokenize(self) -> list[tuple[str, str]]:
        text = self.text.strip()

        if text and not text.endswith(';'):
            text = f"{text};"

        pos = 0
        tokens: list[tuple[str, str]] = []

        while pos < len(text):
            match = None

            for token_name, token_regex in TOKENS:
                match = token_regex.match(text, pos)

                if match:
                    if token_name == 'MISMATCH':
                        context = text[pos:pos + 30].strip()
                        raise SyntaxError(
                            f"Unknown command or syntax error near: {context!r}"
                        )

                    if token_name not in ('SKIP', 'SEMICOLON'):
                        tokens.append((token_name, match.group()))

                    pos = match.end(0)
                    break

            if not match:
                raise SyntaxError(f"Unexpected character at position {pos}: {text[pos]!r}")

        return tokens