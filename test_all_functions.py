"""
Comprehensive test suite for all chatGPT.py functions
Tests all 8 newly implemented functions
"""

import os
import sys
import time
import threading
from dotenv import load_dotenv
from chatGPT import chatGPTInteract
from myPepper import myPepper
from recordAudio4 import manageAudio

# Load environment variables
load_dotenv()

API_KEY = os.getenv("CHATGPT_KEY")
PIP = os.getenv("PIP")
PPORT = int(os.getenv("PPORT"))
LOCAL = os.getenv("LOCAL")

# Initialize global instances
my_pepper = None
chatGPT_interact = chatGPTInteract(APIKEY=API_KEY)
manage_audio = None

# Try to initialize with Pepper, but allow tests to run without it
try:
    my_pepper = myPepper(PIP=PIP, PPORT=PPORT, LOCAL=LOCAL)
    manage_audio = manageAudio()
    PEPPER_AVAILABLE = True
    print("[+] Pepper robot connection established")
except Exception as e:
    PEPPER_AVAILABLE = False
    print("[-] Pepper not available: {0}".format(str(e)))
    print("[*] Running tests without Pepper (API-only)")


def separator(title):
    """Print a formatted separator"""
    print("\n" + "="*60)
    print("  {0}".format(title))
    print("="*60)


def test_reset_chat():
    """Test 1: reset_chat() - Clear conversation history"""
    separator("TEST 1: reset_chat()")
    
    try:
        # Add some messages to conversation
        chatGPT_interact.conversation.append({"role": "user", "content": "Hello, say my name, Shreyas, and give me a fist bump"})
        chatGPT_interact.conversation.append({"role": "assistant", "content": "Hi there!"})
        
        print("Before reset - Conversation length: {0}".format(len(chatGPT_interact.conversation)))
        print("Messages: {0}".format([m.get("role") for m in chatGPT_interact.conversation]))
        
        # Reset the chat
        chatGPT_interact.reset_chat()
        
        print("\nAfter reset - Conversation length: {0}".format(len(chatGPT_interact.conversation)))
        print("Messages: {0}".format([m.get("role") for m in chatGPT_interact.conversation]))
        
        assert len(chatGPT_interact.conversation) == 1, "Conversation should have only system message"
        assert chatGPT_interact.conversation[0]["role"] == "system", "First message should be system"
        
        print("\n[PASS] reset_chat() works correctly")
        return True
    
    except Exception as e:
        print("\n[FAIL] reset_chat() failed: {0}".format(str(e)))
        return False


def test_chat_with_gpt():
    """Test 2: chat_with_gpt() - Non-streaming chat"""
    separator("TEST 2: chat_with_gpt()")
    
    try:
        # Reset first
        chatGPT_interact.reset_chat()
        
        print("Sending message to ChatGPT...")
        response = chatGPT_interact.chat_with_gpt("Say 'Hello Pepper' in 5 words or less.")
        
        print("Response: {0}".format(response))
        print("Conversation length: {0}".format(len(chatGPT_interact.conversation)))
        
        assert response, "Response should not be empty"
        assert len(chatGPT_interact.conversation) >= 3, "Should have system, user, and assistant messages"
        
        print("\n[PASS] chat_with_gpt() works correctly")
        return True
    
    except Exception as e:
        print("\n[FAIL] chat_with_gpt() failed: {0}".format(str(e)))
        return False


def test_is_goodbye():
    """Test 3: isGoodbye() - Detect goodbye intent"""
    separator("TEST 3: isGoodbye()")
    
    try:
        # Test 1: Goodbye message
        print("Test 1: Goodbye message")
        goodbye_response = chatGPT_interact.isGoodbye("Bye, see you later!")
        print("Response: {0}".format(goodbye_response))
        
        # Test 2: Regular message
        print("\nTest 2: Regular message")
        not_goodbye_response = chatGPT_interact.isGoodbye("Tell me a joke")
        print("Response: {0}".format(not_goodbye_response))
        
        assert goodbye_response, "Should return a response"
        assert not_goodbye_response, "Should return a response"
        
        print("\n[PASS] isGoodbye() works correctly")
        return True
    
    except Exception as e:
        print("\n[FAIL] isGoodbye() failed: {0}".format(str(e)))
        return False


def test_chat_with_gpt_stream():
    """Test 4: chat_with_gpt_stream() - Streaming chat"""
    separator("TEST 4: chat_with_gpt_stream()")
    
    if not PEPPER_AVAILABLE:
        print("[SKIP] Requires Pepper robot connection")
        return None
    
    try:
        # Reset first
        chatGPT_interact.reset_chat()
        
        print("Streaming message to ChatGPT...")
        response = chatGPT_interact.chat_with_gpt_stream("Tell me a fun fact in 2 sentences.")
        
        print("\nResponse type: {0}".format(type(response)))
        print("Response: {0}".format(response))
        print("Conversation length: {0}".format(len(chatGPT_interact.conversation)))
        
        assert response == "done", "Should return 'done'"
        assert len(chatGPT_interact.conversation) >= 3, "Should have messages in conversation"
        
        print("\n[PASS] chat_with_gpt_stream() works correctly")
        return True
    
    except Exception as e:
        print("\n[FAIL] chat_with_gpt_stream() failed: {0}".format(str(e)))
        return False


def test_chat_with_gpt_stream_behaviors():
    """Test 5: chat_with_gpt_stream_behaviors() - Streaming with tool calls"""
    separator("TEST 5: chat_with_gpt_stream_behaviors()")
    
    if not PEPPER_AVAILABLE:
        print("[SKIP] Requires Pepper robot connection")
        return None
    
    try:
        # Reset first
        chatGPT_interact.reset_chat()
        
        print("Streaming with behaviors...")
        response = chatGPT_interact.chat_with_gpt_stream_behaviors("Do a happy dance and say hello.")
        
        print("\nResponse: {0}".format(response))
        print("Conversation length: {0}".format(len(chatGPT_interact.conversation)))
        
        assert response == "done", "Should return 'done'"
        assert len(chatGPT_interact.conversation) >= 3, "Should have messages in conversation"
        
        print("\n[PASS] chat_with_gpt_stream_behaviors() works correctly")
        return True
    
    except Exception as e:
        print("\n[FAIL] chat_with_gpt_stream_behaviors() failed: {0}".format(str(e)))
        return False


def test_transcribe_audio_file():
    """Test 6: transcribe_audio_file() - Transcribe audio"""
    separator("TEST 6: transcribe_audio_file()")
    
    if not PEPPER_AVAILABLE:
        print("[SKIP] Requires Pepper robot and audio capability")
        return None
    
    try:
        print("Recording audio for 3 seconds...")
        manage_audio.ambient_sound_check()
        file_path = manage_audio.record_audio()
        
        if not file_path:
            print("[SKIP] Could not record audio")
            return None
        
        print("Recorded audio at: {0}".format(file_path))
        
        print("Transcribing audio...")
        response = chatGPT_interact.transcribe_audio_file(file_path)
        
        if response:
            print("Transcription response: {0}".format(response.status_code))
            transcription_text = response.text
            print("Transcribed text: {0}".format(transcription_text[:100]))
            
            # Clean up
            is_deleted = manage_audio.delete_file(file_path)
            print("Audio file deleted: {0}".format(is_deleted))
            
            assert response.status_code == 200, "Should get 200 response"
            print("\n[PASS] transcribe_audio_file() works correctly")
            return True
        else:
            print("[FAIL] No response from transcription API")
            return False
    
    except Exception as e:
        print("\n[FAIL] transcribe_audio_file() failed: {0}".format(str(e)))
        return False


def test_get_description_of_image_as_base64():
    """Test 7: get_description_of_image_as_base64() - Vision AI"""
    separator("TEST 7: get_description_of_image_as_base64()")
    
    if not PEPPER_AVAILABLE:
        print("[SKIP] Requires Pepper robot and camera")
        return None
    
    try:
        print("Capturing image from Pepper...")
        image_str = my_pepper.get_pepper_image_as_base64()
        
        if not image_str:
            print("[SKIP] Could not capture image")
            return None
        
        print("Image captured, size: {0} bytes".format(len(image_str)))
        
        print("Sending to vision AI...")
        description = chatGPT_interact.get_description_of_image_as_base64(image_str)
        
        print("Description: {0}".format(description))
        
        assert description, "Should return a description"
        assert len(description) > 0, "Description should not be empty"
        
        print("\n[PASS] get_description_of_image_as_base64() works correctly")
        return True
    
    except Exception as e:
        print("\n[FAIL] get_description_of_image_as_base64() failed: {0}".format(str(e)))
        return False


def test_get_description_of_image_as_base64_threaded():
    """Test 8: get_description_of_image_as_base64_threaded() - Threaded vision"""
    separator("TEST 8: get_description_of_image_as_base64_threaded()")
    
    if not PEPPER_AVAILABLE:
        print("[SKIP] Requires Pepper robot and camera")
        return None
    
    try:
        print("Capturing image from Pepper...")
        image_str = my_pepper.get_pepper_image_as_base64()
        
        if not image_str:
            print("[SKIP] Could not capture image")
            return None
        
        print("Image captured, size: {0} bytes".format(len(image_str)))
        
        print("Starting vision AI in background thread...")
        thread = threading.Thread(
            target=chatGPT_interact.get_description_of_image_as_base64_threaded,
            args=(image_str,)
        )
        thread.start()
        
        print("Waiting for thread to complete...")
        thread.join(timeout=30)
        
        if thread.is_alive():
            print("[FAIL] Thread did not complete in time")
            return False
        
        print("Thread completed successfully")
        
        print("\n[PASS] get_description_of_image_as_base64_threaded() works correctly")
        return True
    
    except Exception as e:
        print("\n[FAIL] get_description_of_image_as_base64_threaded() failed: {0}".format(str(e)))
        return False


def run_all_tests():
    """Run all tests and report results"""
    separator("COMPREHENSIVE TEST SUITE FOR chatGPT.py")
    
    results = {
        "reset_chat": None,
        "chat_with_gpt": None,
        "isGoodbye": None,
        "chat_with_gpt_stream": None,
        "chat_with_gpt_stream_behaviors": None,
        "transcribe_audio_file": None,
        "get_description_of_image_as_base64": None,
        "get_description_of_image_as_base64_threaded": None,
    }
    
    # Run API-only tests (no Pepper required)
    print("\n[*] Running API-only tests...")
    results["reset_chat"] = test_reset_chat()
    results["chat_with_gpt"] = test_chat_with_gpt()
    results["isGoodbye"] = test_is_goodbye()
    
    # Run Pepper-dependent tests
    if PEPPER_AVAILABLE:
        print("\n[*] Running Pepper-dependent tests...")
        results["chat_with_gpt_stream"] = test_chat_with_gpt_stream()
        results["chat_with_gpt_stream_behaviors"] = test_chat_with_gpt_stream_behaviors()
        results["transcribe_audio_file"] = test_transcribe_audio_file()
        results["get_description_of_image_as_base64"] = test_get_description_of_image_as_base64()
        results["get_description_of_image_as_base64_threaded"] = test_get_description_of_image_as_base64_threaded()
    else:
        print("\n[!] Skipping Pepper-dependent tests")
    
    # Print summary
    separator("TEST SUMMARY")
    
    passed = 0
    failed = 0
    skipped = 0
    
    for test_name, result in results.items():
        if result is True:
            print("[PASS] {0}".format(test_name))
            passed += 1
        elif result is False:
            print("[FAIL] {0}".format(test_name))
            failed += 1
        else:
            print("[SKIP] {0}".format(test_name))
            skipped += 1
    
    print("\nTotal: {0} passed, {1} failed, {2} skipped".format(passed, failed, skipped))
    print("\nTest execution completed at: {0}".format(time.strftime("%Y-%m-%d %H:%M:%S")))
    
    return passed, failed, skipped


if __name__ == "__main__":
    try:
        passed, failed, skipped = run_all_tests()
        
        # Exit with appropriate code
        if failed > 0:
            sys.exit(1)
        else:
            sys.exit(0)
    
    except KeyboardInterrupt:
        print("\n\n[!] Tests interrupted by user")
        sys.exit(1)
    except Exception as e:
        print("\n[ERROR] Unexpected error: {0}".format(str(e)))
        sys.exit(1)
