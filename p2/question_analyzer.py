import re


class QuestionAnalyzer:

    def analyze(self, question):

        existence_patterns = [
            r"\bdoes\s+[`'\"]?(\w+)[`'\"]?\s+exist",
            r"\bis\s+there\s+(?:a\s+)?(?:function|class)\s+"
            r"(?:called|named)\s+[`'\"]?(\w+)",
        ]

        for pattern in existence_patterns:
            match = re.search(pattern, question, re.IGNORECASE)

            if match:
                return {
                    "intent": "existence",
                    "symbol": match.group(1)
                }

        usage_patterns = [
            r"\bwhere\s+is\s+[`'\"]?(\w+)[`'\"]?\s+used",
            r"\bwhere\s+is\s+[`'\"]?(\w+)[`'\"]?\s+called",
        ]

        for pattern in usage_patterns:
            match = re.search(pattern, question, re.IGNORECASE)

            if match:
                return {
                    "intent": "usage",
                    "symbol": match.group(1)
                }

        return {
            "intent": "general",
            "symbol": None
        }