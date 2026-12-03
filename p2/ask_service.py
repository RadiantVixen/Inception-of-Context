
class AskService:
    def __init__(
        self,
        analyzer,
        symbol_resolver,
        hybrid_retriever,
        generator
    ):
        self.analyzer = analyzer
        self.symbol_resolver = symbol_resolver
        self.hybrid_retriever = hybrid_retriever
        self.generator = generator

    def retrieve_context(self, question, top_k=5):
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
            top_k=top_k
        )

        return {
            "intent": intent,
            "context": results,
            "symbol": symbol
        }

    def answer(self, question, top_k=5):
        retrieved = self.retrieve_context(question, top_k)

        context = retrieved["context"]

        if not context:
            return {
                "question": question,
                "answer": (
                    "I couldn't find relevant code in "
                    "the indexed codebase."
                ),
                "sources": []
            }

        generated_answer = self.generator.generate(
            question,
            context
        )

        sources = []

        for chunk in context:
            metadata = chunk.get("metadata", chunk)

            sources.append({
                "file_path": metadata.get("file_path"),
                "name": metadata.get("name"),
                "start_line": metadata.get("start_line"),
                "end_line": metadata.get("end_line")
            })

        return {
            "question": question,
            "answer": generated_answer,
            "sources": sources,
            "retrieved_chunks": len(context)
        }
