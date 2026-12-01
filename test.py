from p1.indexer import CodeIndexer

from p2.retriever import CodeRetriever
from p2.bm25_retriever import BM25Retriever
from p2.hybrid_retriever import HybridRetriever
from p2.symbol_resolver import SymbolResolver
from p2.question_analyzer import QuestionAnalyzer
from p2.ask_service import AskService


indexer = CodeIndexer()

vector = CodeRetriever(indexer)
bm25 = BM25Retriever(indexer)

hybrid = HybridRetriever(vector, bm25)

resolver = SymbolResolver(indexer)
analyzer = QuestionAnalyzer()

ask_service = AskService(
    analyzer,
    resolver,
    hybrid
)

questions = [
    "Does authenticate exist?",
    "Where is authenticate used?",
    "How does authentication work?"
]

for question in questions:

    print("\nQUESTION:", question)

    result = ask_service.retrieve_context(question)

    print("INTENT:", result["intent"])
    print("CONTEXT:", result["context"])

