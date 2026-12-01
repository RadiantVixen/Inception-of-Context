
class SymbolResolver:

    def __init__(self, indexer):
        self.store = indexer.store

    def resolve(self, symbol_name):

        results = self.store.find_symbol(symbol_name)

        matches = []

        for i in range(len(results["ids"])):

            matches.append({
                "name": results["metadatas"][i]["name"],
                "type": results["metadatas"][i]["type"],
                "file_path": results["metadatas"][i]["file_path"],
                "start_line": results["metadatas"][i]["start_line"],
                "end_line": results["metadatas"][i]["end_line"],
                "content": results["documents"][i]
            })

        return {
            "symbol": symbol_name,
            "exists": len(matches) > 0,
            "matches": matches
        }
