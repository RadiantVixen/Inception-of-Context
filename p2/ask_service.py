from events import event_manager


class AskService:
    def __init__(
        self,
        analyzer,
        symbol_resolver,
        hybrid_retriever,
        generator,
        conversation_store
    ):
        self.analyzer = analyzer
        self.symbol_resolver = symbol_resolver
        self.hybrid_retriever = hybrid_retriever
        self.generator = generator
        self.conversation_store = conversation_store

    def retrieve_context(self, question, top_k=5):
        analysis = self.analyzer.analyze(question)
        intent = analysis["intent"]
        symbol = analysis["symbol"]

        if intent == "existence":
            result = self.symbol_resolver.resolve(symbol)
            context = result["matches"]
            event_manager.record(
                "p2",
                "context.retrieved",
                {"intent": intent, "chunks": len(context)}
            )
            return {
                "intent": intent,
                "symbol_result": result,
                "context": context
            }

        results = self.hybrid_retriever.retrieve(
            question,
            top_k=top_k
        )
        event_manager.record(
            "p2",
            "context.retrieved",
            {
                "intent": intent,
                "chunks": len(results),
                "top_k": top_k
            }
        )
        return {
            "intent": intent,
            "context": results,
            "symbol": symbol
        }

    def answer(self, question, session_id, top_k=5):
        event_manager.record(
            "p2",
            "ask.started",
            {"session_id": session_id, "top_k": top_k}
        )
        try:
            history = self.conversation_store.get_history(session_id)
            retrieved = self.retrieve_context(question, top_k)
            context = retrieved["context"]

            if not context:
                answer = (
                    "I couldn't find relevant code in "
                    "the indexed codebase."
                )
            else:
                answer = self.generator.generate(
                    question,
                    context,
                    history
                )

            self.conversation_store.add_message(
                session_id, "user", question
            )
            self.conversation_store.add_message(
                session_id, "assistant", answer
            )
        except Exception as error:
            event_manager.record(
                "p2",
                "ask.failed",
                {
                    "session_id": session_id,
                    "error_type": type(error).__name__
                }
            )
            raise

        event_manager.record(
            "p2",
            "ask.completed",
            {
                "session_id": session_id,
                "retrieved_chunks": len(context)
            }
        )
        return {
            "session_id": session_id,
            "question": question,
            "answer": answer,
            "retrieved_chunks": len(context)
        }

    def answer_stream(self, question, session_id, top_k=5):
        event_manager.record(
            "p2",
            "ask_stream.started",
            {"session_id": session_id, "top_k": top_k}
        )
        try:
            history = self.conversation_store.get_history(session_id)
            retrieved = self.retrieve_context(question, top_k)
            context = retrieved["context"]

            if not context:
                answer = (
                    "I couldn't find relevant code in "
                    "the indexed codebase."
                )
            else:
                answer_parts = []
                for token in self.generator.generate_stream(
                    question,
                    context,
                    history
                ):
                    answer_parts.append(token)
                    yield token
                answer = "".join(answer_parts)

            self.conversation_store.add_message(
                session_id, "user", question
            )
            self.conversation_store.add_message(
                session_id, "assistant", answer
            )
        except Exception as error:
            event_manager.record(
                "p2",
                "ask_stream.failed",
                {
                    "session_id": session_id,
                    "error_type": type(error).__name__
                }
            )
            raise

        event_manager.record(
            "p2",
            "ask_stream.completed",
            {
                "session_id": session_id,
                "retrieved_chunks": len(context)
            }
        )
