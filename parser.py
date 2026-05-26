import re


class Parser:
\
\
\
\
\
\
\
\
\
\
\
\
       

    def __init__(self, tokens: list[tuple[str, str]]):
        self.tokens = tokens
        self.pos = 0

                                                                                

    def parse(self) -> list[str]:
        commands: list[str] = []
        while self.pos < len(self.tokens):
            token_type, token_value = self.tokens[self.pos]
            method = getattr(self, f"_parse_{token_type.lower()}", None)
            if not method:
                raise NotImplementedError(
                    f"'{token_type}' is not a recognised DataScript command."
                )
            commands.append(method(token_value))
            self.pos += 1
        return commands

                                                                                

    @staticmethod
    def _quoted_values(token: str) -> list[str]:
                                                                 
        return re.findall(r"'([^']*)'", token)

    def _require_quoted_values(self, token: str, count: int, command: str) -> list[str]:
        values = self._quoted_values(token)
        if len(values) < count:
            raise ValueError(f"Malformed {command} command: {token!r}")
        return values

    @staticmethod
    def _require_match(pattern: str, token: str, command: str) -> re.Match:
        match = re.search(pattern, token)
        if not match:
            raise ValueError(f"Malformed {command} command: {token!r}")
        return match

    @staticmethod
    def _normalize_condition(condition: str) -> str:
                                                                  
        condition = re.sub(r'(?<![<>=!])=(?!=)', '==', condition)
        condition = re.sub(r'\bAND\b', ' and ', condition, flags=re.IGNORECASE)
        condition = re.sub(r'\bOR\b',  ' or ',  condition, flags=re.IGNORECASE)
        condition = re.sub(r'\bNOT\b', ' not ', condition, flags=re.IGNORECASE)
        return re.sub(r'\s+', ' ', condition).strip()

    @staticmethod
    def _stat_code(operation: str, column: str) -> str:
                                                                              
        return (
            f"result = {{'operation': {operation!r}, 'column': {column!r}, "
            f"'value': df[{column!r}].{operation}()}}"
        )

                                                                               

    def _parse_fetch(self, token: str) -> str:
        match = self._require_match(
            r"FETCH\s+(.+?)(?:\s+WHERE\s+(.+?))?\s*;?$",
            token, "FETCH",
        )
        columns_part = match.group(1).strip()
        condition    = match.group(2)

        columns = ["*"]
        if columns_part != "*":
            columns = [c.strip() for c in columns_part.split(",") if c.strip()]
            if not columns:
                raise ValueError(f"Malformed FETCH command: {token!r}")

        normalized_condition = self._normalize_condition(condition) if condition else None

        lines = [
            f"fetch_result = run_fetch_query(df, {columns!r}, {normalized_condition!r})",
            "df = fetch_result.copy()",
            "result = fetch_result.copy()",
        ]
        return "\n".join(lines)

                                                                               

    def _parse_save(self, token: str) -> str:
        file_name = self._require_quoted_values(token, 1, "SAVE")[0]
        return f"output_filename = {file_name!r}"

                                                                               

    def _parse_drop(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "DROP")[0]
        return f"df = df.drop(columns=[{col!r}])"

                                                                               

    def _parse_rename(self, token: str) -> str:
        old, new = self._require_quoted_values(token, 2, "RENAME")[:2]
        return f"df = df.rename(columns={{{old!r}: {new!r}}})"

                                                                               

    def _parse_head(self, token: str) -> str:
        match = re.search(r"HEAD(?:\s+(\d+))?\s*;?", token)
        n = int(match.group(1)) if match and match.group(1) else 5
        return f"df = df.head({n})"

                                                                               

    def _parse_tail(self, token: str) -> str:
        match = re.search(r"TAIL(?:\s+(\d+))?\s*;?", token)
        n = int(match.group(1)) if match and match.group(1) else 5
        return f"df = df.tail({n})"

                                                                               

    def _parse_sort(self, token: str) -> str:
        match = self._require_match(
            r"SORT\s+'([^']+)'\s*(ASC|DESC)?\s*;", token, "SORT"
        )
        col       = match.group(1)
        order     = (match.group(2) or "ASC").upper()
        ascending = order != "DESC"
        return f"df = df.sort_values(by={col!r}, ascending={ascending})"

                                                                               

    def _parse_sample(self, token: str) -> str:
        match = self._require_match(r"SAMPLE\s+(\d+)\s*;", token, "SAMPLE")
        n = int(match.group(1))
        return f"df = df.sample(min({n}, len(df)))"

                                                                               

    def _parse_dropna(self, token: str) -> str:
        return "df = df.dropna()"

                                                                               

    def _parse_fillna(self, token: str) -> str:
        col, val = self._require_quoted_values(token, 2, "FILLNA")[:2]
        return f"df[{col!r}] = df[{col!r}].fillna({val!r})"

                                                                               

    def _parse_drop_duplicates(self, token: str) -> str:
        return "df = df.drop_duplicates()"

                                                                               

    def _parse_describe(self, token: str) -> str:
        return "result = df.describe(include='all').reset_index()"

                                                                               

    def _parse_info(self, token: str) -> str:
        return "\n".join([
            "buffer = io.StringIO()",
            "df.info(buf=buffer)",
            "result = buffer.getvalue()",
        ])

                                                                               

    def _parse_shape(self, token: str) -> str:
        return "result = {'rows': int(df.shape[0]), 'columns': int(df.shape[1])}"

                                                                               

    def _parse_columns(self, token: str) -> str:
        return "result = df.columns.tolist()"

                                                                               

    def _parse_isnull(self, token: str) -> str:
        return "result = df.isnull()"

                                                                               

    def _parse_notnull(self, token: str) -> str:
        return "result = df.notnull()"

                                                                               

    def _parse_value_counts(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "VALUE_COUNTS")[0]
        return (
            f"result = df[{col!r}].value_counts(dropna=False)"
            f".rename_axis('value').reset_index(name='count')"
        )

                                                                               

    def _parse_filter(self, token: str) -> str:
        condition = self._require_quoted_values(token, 1, "FILTER")[0]
        return f"df = df.query({condition!r})"

                                                                               

    def _parse_replace(self, token: str) -> str:
        old, new, col = self._require_quoted_values(token, 3, "REPLACE")[:3]
        return f"df[{col!r}] = df[{col!r}].replace({old!r}, {new!r})"

                                                                               

    def _parse_strip(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "STRIP")[0]
        return f"df[{col!r}] = df[{col!r}].astype(str).str.strip()"

                                                                               

    def _parse_lower(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "LOWER")[0]
        return f"df[{col!r}] = df[{col!r}].astype(str).str.lower()"

                                                                               

    def _parse_upper(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "UPPER")[0]
        return f"df[{col!r}] = df[{col!r}].astype(str).str.upper()"

                                                                               

    def _parse_concat(self, token: str) -> str:
        col1, col2, new_col = self._require_quoted_values(token, 3, "CONCAT")[:3]
        return (
            f"df[{new_col!r}] = df[{col1!r}].astype(str) + "
            f"df[{col2!r}].astype(str)"
        )

                                                                               

    def _parse_sum(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "SUM")[0]
        return self._stat_code("sum", col)

                                                                               

    def _parse_mean(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "MEAN")[0]
        return self._stat_code("mean", col)

                                                                               

    def _parse_min(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "MIN")[0]
        return self._stat_code("min", col)

                                                                               

    def _parse_max(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "MAX")[0]
        return self._stat_code("max", col)

                                                                               

    def _parse_count(self, token: str) -> str:
        col = self._require_quoted_values(token, 1, "COUNT")[0]
        return self._stat_code("count", col)

                                                                               

    def _parse_groupby(self, token: str) -> str:
        col, agg = self._require_quoted_values(token, 2, "GROUPBY")[:2]
        return f"df = df.groupby({col!r}).agg({agg!r}).reset_index()"
