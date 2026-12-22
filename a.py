from dotenv import load_dotenv
load_dotenv()
from app.agent import web_search
print(web_search("generative AI", "techies", "latest Bigg Boss winner"))