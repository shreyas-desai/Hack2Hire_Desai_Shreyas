import os
import sys
from dotenv import load_dotenv
from chatGPT import chatGPTInteract
from myPepper import myPepper

# Load environment variables
load_dotenv()

API_KEY = os.getenv("CHATGPT_KEY")
PIP = os.getenv("PIP")
PPORT = int(os.getenv("PPORT"))
LOCAL = os.getenv("LOCAL")

# Initialize
my_pepper = myPepper(PIP=PIP, PPORT=PPORT, LOCAL=LOCAL)
chatGPT_interact = chatGPTInteract(APIKEY=API_KEY)

# # Test 1: Basic streaming (no behaviors)
# print("=== Test 1: Basic Streaming ===")
# response = chatGPT_interact.chat_with_gpt_stream("Hello, introduce yourself briefly and say my name, Shreyas")
# print("Response: {0}".format(response))

# Test 2: Streaming with behaviors and personality switching
print("\n=== Test 2: Streaming with Behaviors ===")
response = chatGPT_interact.chat_with_gpt_stream_behaviors("Tell me a joke and do a funny behavior")
print("Response: {0}".format(response))

print("\nTests completed!")