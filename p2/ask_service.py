class AskService:

    def __init__(
        self,
        analyzer,
        symbol_resolver,
        hybrid_retriever
    ):
        self.analyzer = analyzer
        self.symbol_resolver = symbol_resolver
        self.hybrid_retriever = hybrid_retriever

    def retrieve_context(self, question):

        analysis = self.analyzer.analyze(question)

        intent = analysis["intent"]
        symbol = analysis["symbol"]

        if intent == "existence":

            result = self.symbol_resolver.resolve(symbol)

            return {
                "intent": intent,
                "symbol_result": result,
                "context": result["matches"]
            }

        results = self.hybrid_retriever.retrieve(
            question,
            top_k=5
        )

        response = {
            "intent": intent,
            "context": results
        }

        if symbol:
            response["symbol"] = symbol

        return response