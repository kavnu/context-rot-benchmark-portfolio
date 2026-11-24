"""config.py - the ONLY place where settings live. Every other file imports from here."""
import os, json
try:                                          
    from dotenv import load_dotenv; load_dotenv()
except ImportError:
    pass

MODEL = "anthropic/claude-haiku-5.5"          # answer model for EVERY strategy
EMBED_MODEL = "openai/text-embedding-3-small"
RERANK_MODEL = "cohere/rerank-5-fast"         # same reranker as lab 7 (query.py)
USE_RERANK = False                            
BASE_URL = "https://openrouter.ai/api/v1"
PROVIDER = "anthropic"                        
MOCK = os.environ.get("MOCK") == "1"          

MAX_TOKENS = 64          
REASONING = {"enabled": False}   
UNCACHED_SAMPLE = 20  
                          
WORKERS = 4              
REPS = 1

DATA_DIR = "data"
SUFFIX = "_mock" if MOCK else ""
SEED = 444
CALIBRATION = f"{DATA_DIR}/calibration{SUFFIX}.json"


def chars_per_token():
    """Measured once by run.py (real tokens of Haiku 5.5). 3.1 is only the starting guess."""
    if os.path.exists(CALIBRATION):
        return json.load(open(CALIBRATION))["chars_per_token"]
    return 3.1


CHARS_PER_TOKEN = chars_per_token()
LENGTHS = [16_000, 48_000, 96_000]   # context sizes in REAL prompt tokens; 96k stays under the 100k price tier
L_STD = 48_000                       # the size used for the head-to-head table and for compression
PART_CHARS = 24_000                  # one KB "file" is at most this many characters
N_FACTS = 50                         # planted facts, 10 per position bin
N_CONTRA = 10                        # of these, how many also get an OUTDATED value planted elsewhere (contradiction)
N_NEAR = 10                          # ... and how many get a look-alike sibling helper (fnSync) with a different value right next to them
N_NAMEFREE = 20                      # questions that describe the helper instead of naming it (harder)
N_UNANSWERABLE = 15                  # look-alike questions with NO answer (measure made-up answers)
DEPTH_BINS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]

# ---- hard spending cap -----------------------------------------------
BUDGET_USD = 2.0           # run.py stops before a call that would pass this (expected spend is ~$1)
RERANK_COST_GUESS = 0.002  # USD per billed rerank call 
RERANK_TOP_N = 5


PRICE_LO = dict(inp=1.0e-7, out=5.0e-7, read=1.0e-8, w5m=1.25e-7, w1h=2.0e-7) 
PRICE_HI = dict(inp=5.0e-7, out=2.5e-6, read=5.0e-8, w5m=6.25e-7, w1h=1.0e-6) 
PRICE_EMBED = 2.0e-8  

N_CANDIDATES = 25
RAG_K = [1, 2, 3, 4, 5]
RAG_CHUNKING = [400, 1200, "heading"] 
RAG_METHOD = ["dense", "bm25", "hybrid"]
GRID_RERANK_CHUNKINGS = [1200, "heading"]
GRID_RERANK_METHODS = ["dense", "hybrid"]
COMPRESS_RATIOS = [0.10, 0.50]

RESULTS = f"results/{'mock_' if MOCK else ''}results.csv"
GRID = RESULTS.replace("results.csv", "retrieval_grid.csv")
SETUP_LOG = RESULTS.replace("results.csv", "setup_costs.jsonl")
BEST_RAG_FILE = RESULTS.replace("results.csv", "best_rag.json")
