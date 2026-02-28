
import json
import requests
import os
import re
import datetime
import threading
import sharedVars
from myPepper import myPepper
from dotenv import load_dotenv



# Load environment variables from the .env file
load_dotenv()

# Personalities loaded
PREPROMPT_SPICY = os.getenv("PREPROMPT1") #Spicy
PREPROMPT_SPICY_COLOR = os.getenv("PREPROMPTEARCOLOR1") #Spicy

PREPROMPT_EVENT = os.getenv("PREPROMPT2") #Event Nice
PREPROMPT_EVENT_COLOR = os.getenv("PREPROMPTEARCOLOR2") #Event Nice

# Access the environment variables
API_KEY = os.getenv("CHATGPT_KEY")
TRANSCRIPTIONURL = os.getenv("TRANSCRIPTIONURL")
TRANSCRIPTIONMODEL = os.getenv("TRANSCRIPTIONMODEL")
CHATURL = os.getenv("CHATURL")
CHATMODEL = os.getenv("CHATMODEL")
GOODBYEPERSONA = os.getenv("GOODBYEPERSONA")
IMAGE_PROMPT = os.getenv("IMAGE_PROMPT")
PREPROMPT = PREPROMPT_EVENT
IMAGE_PREPROMPT = os.getenv("IMAGE_PREPROMPT")

BEHAVIORS_METHOD_DESCRIPTION = os.getenv("BEHAVIORS_METHOD_DESCRIPTION")
BEHAVIORS_ENUM = os.getenv("BEHAVIORS_ENUM")
print(BEHAVIORS_ENUM)
BEHAVIORS_ENUM = json.loads(BEHAVIORS_ENUM)
BEHAVIORS_DESCRIPTION = os.getenv("BEHAVIORS_DESCRIPTION")

PERSONALITIES_METHOD_DESCRIPTION = os.getenv("PERSONALITIES_METHOD_DESCRIPTION")
PERSONALITIES_ENUM = os.getenv("PERSONALITIES_ENUM")
PERSONALITIES_ENUM = json.loads(PERSONALITIES_ENUM)
PERSONALITIES_DESCRIPTION = os.getenv("PERSONALITIES_DESCRIPTION")

PIP = os.getenv("PIP")
PPORT = int(os.getenv("PPORT"))
LOCAL = os.getenv("LOCAL")

PERSONALITY = "PREPROMPT_EVENT"

ALLPREPROMPT = PREPROMPT + "\n\n [THIS IS WHAT YOUR ROBOT EYES SEE: " + IMAGE_PREPROMPT + " :]"

class chatGPTInteract():

    def __init__(self,  APIKEY):
        self.APIKEY = APIKEY
        if __name__ != "__main__":
            self.my_pepper = myPepper(PIP=PIP, PPORT=PPORT, LOCAL=LOCAL)

        # Initialize conversation with a persona prompt
        self.conversation = [
            {"role": "system", "content": ALLPREPROMPT}
        ]

        self.stop_thread = False  # Initialize the stop flag

    def rotate_eyes(self):
        """
        Loop that animates Pepper's eyes while waiting for a response.
        Runs in a background thread until self.stop_thread is True.
        Calls self.my_pepper.change_eye_color_with_turn() to show rotating white/gray eye effect.
        Used as a 'waiting' indicator during AI processing.
        """
        while not self.stop_thread:
            print("--- MAIN - rotate_eyes")
            self.my_pepper.change_eye_color_with_turn(200, 200, 200, 1, 1)
            #time.sleep(0.1)  # Wait for 1 second before repeating
            
    def start_rotate_eyes_thread(self):
        """
        Start the eye-rotation thread.
        Resets self.stop_thread to False, creates and starts a thread running rotate_eyes().
        """
        self.stop_thread = False  # Make sure the flag is reset when starting
        self.rotate_eyes_thread = threading.Thread(target=self.rotate_eyes)
        self.rotate_eyes_thread.start()
    
    def stop_rotate_eyes_thread(self):
        """
        Stop the eye-rotation thread.
        Sets self.stop_thread to True and joins the thread so it exits cleanly.
        """
        self.stop_thread = True  # Set the flag to signal the thread to stop
        self.rotate_eyes_thread.join()  # Wait for the thread to finish its current task and exit

    def update_conversation_preprompt(self):
        print("--- update_conversation_preprompt ---")
        for node in self.conversation:
            if node["role"] == "system":
                node["content"] = ALLPREPROMPT
                break  # Exit the loop after updating the first 'system' node

    def get_description_of_image_as_base64(self, image_str):
        """
        Use vision AI to describe an image.
        Sends base64 image to the vision API (e.g., GPT-4o) with IMAGE_PROMPT.
        Parses JSON response and returns the text description.
        Handles non-200 responses and returns error message string.
        """
        try:
            response = requests.post(
                CHATURL,
                headers={"Authorization": "Bearer {0}".format(self.APIKEY)},
                json={
                    "model": "gpt-4-vision-preview",
                    "messages": [
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": IMAGE_PROMPT},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": "data:image/jpeg;base64,{0}".format(image_str)}
                                }
                            ]
                        }
                    ]
                }
            )
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print("Error describing image: {0}".format(str(e)))
            return "I couldn't see that clearly."

    def get_description_of_image_as_base64_threaded(self, image_str):
        """
        Run image description in a background thread and update context.
        Calls get_description_of_image_as_base64(), then updates IMAGE_PREPROMPT
        and ALLPREPROMPT with the result, and calls update_conversation_preprompt().
        """
        global IMAGE_PREPROMPT, ALLPREPROMPT
        description = self.get_description_of_image_as_base64(image_str)
        IMAGE_PREPROMPT = description
        ALLPREPROMPT = PREPROMPT + "\n\n [THIS IS WHAT YOUR ROBOT EYES SEE: " + IMAGE_PREPROMPT + " :]"
        self.update_conversation_preprompt()

    def add_period_to_newlines(self, input_string):
        """
        Add periods before newlines for TTS formatting.
        Replaces \\r\\n, \\n, and \\r with .\\r\\n, .\\n, and .\\r respectively.
        Returns the modified string.
        """
        # Replace carriage returns and newlines with period + carriage return/newline
        modified_string = input_string.replace("\r\n", ".\r\n")  # for Windows-style line endings
        modified_string = modified_string.replace("\n", ".\n")   # for UNIX-style line endings
        modified_string = modified_string.replace("\r", ".\r")   # for old Mac-style line endings
        
        return modified_string
    
    def filter_text(self, text):
        """
        Sanitize text for TTS and API use.
        Removes non-ASCII or unwanted characters, replaces newlines with spaces.
        Keeps letters, digits, whitespace, and common punctuation ('\",.!?:;-).
        Returns the filtered string.
        """
        filtered_text = text

        #pattern = r'[^\x00-\x7F]'  # Matches any character outside the ASCII range (0-127)
        #filtered_text = re.sub(pattern, '', text)
        
        pattern = r'[^\w\s\'",.!?:;-]' #Matches and filters out strange characters.
        filtered_text = re.sub(pattern, ' ', filtered_text.replace('\n', ' '))

        #print("--- CHATGPT -> FILTER_TEXT -> TEXT = " + str(filtered_text))

        #filtered_text = self.add_period_to_newlines(filtered_text)

        return filtered_text
    
    def isGoodbye(self, message):
        """
        Determine if the user's message indicates they are saying goodbye.
        Sends message to API with GOODBYEPERSONA as system prompt.
        Returns the model's response (e.g., 'yes' or 'no').
        Note: Current implementation has a bug - uses self.conversation instead of goodbye-specific messages.
        """
        try:
            goodbye_messages = [
                {"role": "system", "content": GOODBYEPERSONA},
                {"role": "user", "content": message}
            ]
            response = requests.post(
                CHATURL,
                headers={"Authorization": "Bearer {0}".format(self.APIKEY)},
                json={"model": CHATMODEL, "messages": goodbye_messages}
            )
            return response.json()["choices"][0]["message"]["content"]
        except Exception as e:
            print("Error checking goodbye: {0}".format(str(e)))
            return "no"

    def reset_chat(self):
        """
        Reset the conversation to the current personality.
        Replaces self.conversation with a single system message containing ALLPREPROMPT.
        Clears prior turns while preserving the current personality.
        """
        self.conversation = [
            {"role": "system", "content": ALLPREPROMPT}
        ]

    def chat_with_gpt_stream(self, message):
        """
        Stream ChatGPT response and speak it sentence-by-sentence via Pepper.
        Filters message, appends to conversation, sends streaming request to chat API.
        Parses SSE chunks, accumulates text until sentence-ending punctuation (. ! ?).
        For each complete sentence: filters and calls self.my_pepper.have_pepper_say().
        Appends full assistant reply to conversation. Returns 'done'.
        """
        filtered_message = self.filter_text(message)
        self.conversation.append({"role": "user", "content": filtered_message})
        
        try:
            response = requests.post(
                CHATURL,
                headers={"Authorization": "Bearer {0}".format(self.APIKEY)},
                json={
                    "model": CHATMODEL,
                    "messages": self.conversation,
                    "stream": True
                },
                stream=True
            )
            
            full_reply = ""
            sentence_buffer = ""
            
            for line in response.iter_lines():
                if line:
                    if isinstance(line, bytes):
                        line = line.decode('utf-8')
                    if line.startswith("data: "):
                        data = line[6:]  # Remove "data: " prefix
                        if data == "[DONE]":
                            # End of stream, speak any remaining text
                            if sentence_buffer.strip():
                                filtered_sentence = self.filter_text(sentence_buffer)
                                self.my_pepper.have_pepper_say(filtered_sentence)
                            break
                        
                        try:
                            chunk = json.loads(data)
                            delta = chunk.get("choices", [{}])[0].get("delta", {})
                            text = delta.get("content", "")
                            
                            if text:
                                full_reply += text
                                sentence_buffer += text
                                
                                # Check if we've hit a sentence boundary
                                if any(sentence_buffer.rstrip().endswith(punct) for punct in '.!?'):
                                    filtered_sentence = self.filter_text(sentence_buffer)
                                    self.my_pepper.have_pepper_say(filtered_sentence)
                                    sentence_buffer = ""
                        except (ValueError, KeyError):
                            continue
            
            # Add the full reply to conversation history
            self.conversation.append({"role": "assistant", "content": full_reply})
            return "done"
        
        except Exception as e:
            print("Error in chat_with_gpt_stream: {0}".format(str(e)))
            return "done"

    def chat_with_gpt_stream_behaviors(self, message):
        """
        Stream ChatGPT response with tool calls for behaviors and personality switching.
        Filters message, appends to conversation, starts eye-rotation thread.
        Sends streaming request with tools: perform_behavior, change_personality.
        Parses streaming chunks for text and tool_calls. On sentence boundaries: stops eye
        rotation, sets eye color by personality, calls have_pepper_say() if ISNEAR.
        If tool called: perform_behavior runs behavior in thread; change_personality updates
        PREPROMPT/PERSONALITY/ALLPREPROMPT, resets chat, re-adds user message.
        Makes second request with tool_choice='none' if tool was called.
        Appends assistant response to conversation. Returns 'done'.
        """
        global PREPROMPT, PERSONALITY, ALLPREPROMPT
        
        filtered_message = self.filter_text(message)
        self.conversation.append({"role": "user", "content": filtered_message})
        
        # Define tools for the API
        tools = [
            {
                "type": "function",
                "function": {
                    "name": "perform_behavior",
                    "description": BEHAVIORS_METHOD_DESCRIPTION,
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "behavior_name": {
                                "type": "string",
                                "enum": BEHAVIORS_ENUM,
                                "description": BEHAVIORS_DESCRIPTION
                            }
                        },
                        "required": ["behavior_name"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "change_personality",
                    "description": PERSONALITIES_METHOD_DESCRIPTION,
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "personality_name": {
                                "type": "string",
                                "enum": PERSONALITIES_ENUM,
                                "description": PERSONALITIES_DESCRIPTION
                            }
                        },
                        "required": ["personality_name"]
                    }
                }
            }
        ]
        
        try:
            # Start the eye rotation in a background thread
            self.start_rotate_eyes_thread()
            
            response = requests.post(
                CHATURL,
                headers={"Authorization": "Bearer {0}".format(self.APIKEY)},
                json={
                    "model": CHATMODEL,
                    "messages": self.conversation,
                    "tools": tools,
                    "stream": True
                },
                stream=True
            )
            
            full_reply = ""
            sentence_buffer = ""
            tool_calls = []
            tool_call_map = {}  # Map to accumulate tool call data by ID
            tool_called = False
            buffer = ""  # Buffer for incomplete JSON
            
            for line in response.iter_lines():
                if line:
                    if isinstance(line, bytes):
                        line = line.decode('utf-8')
                    if line.startswith("data: "):
                        data = line[6:]
                        if data == "[DONE]":
                            print("Stream ended with [DONE]")
                            break
                        
                        if data.strip():  # Only process non-empty data
                            buffer += data  # Accumulate in buffer
                            
                            try:
                                # Try to parse the accumulated buffer
                                chunk = json.loads(buffer)
                                delta = chunk.get("choices", [{}])[0].get("delta", {})
                                
                                # Handle text content
                                text = delta.get("content", "")
                                if text:
                                    full_reply += text
                                    sentence_buffer += text
                                    
                                    # On sentence boundary
                                    if any(sentence_buffer.rstrip().endswith(punct) for punct in '.!?'):
                                        try:
                                            self.stop_rotate_eyes_thread()
                                        except:
                                            pass
                                        
                                        # Set eye color based on personality
                                        if PERSONALITY == "PREPROMPT_SPICY":
                                            self.my_pepper.change_eye_color(PREPROMPT_SPICY_COLOR)
                                        else:
                                            self.my_pepper.change_eye_color(PREPROMPT_EVENT_COLOR)
                                        
                                        if sharedVars.ISNEAR:
                                            filtered_sentence = self.filter_text(sentence_buffer)
                                            self.my_pepper.have_pepper_say(filtered_sentence)
                                        
                                        sentence_buffer = ""
                                        try:
                                            self.start_rotate_eyes_thread()
                                        except:
                                            pass
                                
                                # Handle tool calls
                                tool_use = delta.get("tool_calls", [])
                                if tool_use:
                                    for tool in tool_use:
                                        tool_id = tool.get("id")
                                        if tool_id:
                                            if tool_id not in tool_call_map:
                                                tool_call_map[tool_id] = {
                                                    "id": tool_id,
                                                    "function": {
                                                        "name": "",
                                                        "arguments": ""
                                                    }
                                                }
                                            tool_called = True
                                        
                                        # Accumulate function name
                                        if "function" in tool:
                                            func = tool.get("function", {})
                                            if "name" in func and func["name"]:
                                                tool_call_map[tool_id]["function"]["name"] = func["name"]
                                            # Accumulate arguments (they come in chunks)
                                            if "arguments" in func:
                                                tool_call_map[tool_id]["function"]["arguments"] += func.get("arguments", "")
                                
                                # Successfully parsed, clear buffer
                                buffer = ""
                                
                            except ValueError:
                                # Incomplete JSON, keep buffering
                                pass
                            except (KeyError, TypeError) as e:
                                print("Error parsing JSON chunk: {0}".format(str(e)))
                                print("Data was: {0}".format(data[:100]))
                                buffer = ""  # Clear buffer on error
                                continue
            
            # Stop eye rotation
            try:
                self.stop_rotate_eyes_thread()
            except Exception as e:
                print("Error stopping eye rotation: {0}".format(str(e)))
            
            # Convert tool_call_map to list
            if tool_call_map:
                tool_calls = list(tool_call_map.values())
            
            # Process tool calls
            if tool_called and tool_calls:
                for tool_call in tool_calls:
                    try:
                        function_name = tool_call.get("function", {}).get("name")
                        function_args_str = tool_call.get("function", {}).get("arguments", "")
                        
                        print("Processing tool: {0} with args: {1}".format(function_name, function_args_str[:50]))
                        
                        if not function_args_str or function_args_str.strip() == "":
                            print("Skipping tool call with empty arguments")
                            continue
                        
                        function_args = json.loads(function_args_str)
                        
                        if function_name == "perform_behavior":
                            behavior = function_args.get("behavior_name")
                            print("Executing behavior: {0}".format(behavior))
                            behavior_thread = threading.Thread(
                                target=self.my_pepper.start_behavior,
                                args=(behavior,)
                            )
                            behavior_thread.start()
                        
                        elif function_name == "change_personality":
                            personality = function_args.get("personality_name")
                            print("Changing personality to: {0}".format(personality))
                            
                            if personality == "PERSONALITY_SPICY":
                                PREPROMPT = PREPROMPT_SPICY
                                PERSONALITY = "PREPROMPT_SPICY"
                            elif personality == "PERSONALITY_EVENT":
                                PREPROMPT = PREPROMPT_EVENT
                                PERSONALITY = "PREPROMPT_EVENT"
                            
                            ALLPREPROMPT = PREPROMPT + "\n\n [THIS IS WHAT YOUR ROBOT EYES SEE: " + IMAGE_PREPROMPT + " :]"
                            self.reset_chat()
                            self.conversation.append({"role": "user", "content": filtered_message})
                    
                    except (ValueError, KeyError, TypeError) as e:
                        print("Error processing tool call: {0}".format(str(e)))
                        continue
                
                # Make second request without tools after tool was called
                try:
                    # Add the tool calls to conversation
                    tool_calls_for_message = []
                    for tool_id, tool_data in tool_call_map.items():
                        tool_calls_for_message.append({
                            "id": tool_id,
                            "type": "function",
                            "function": tool_data["function"]
                        })
                    
                    if tool_calls_for_message:
                        self.conversation.append({
                            "role": "assistant",
                            "content": full_reply if full_reply else None,
                            "tool_calls": tool_calls_for_message
                        })
                        
                        # Add tool results (empty for now, can be extended)
                        for tool_call in tool_calls_for_message:
                            self.conversation.append({
                                "role": "tool",
                                "tool_call_id": tool_call["id"],
                                "content": "Tool executed successfully"
                            })
                    
                    # Now make final request for a follow-up response
                    response = requests.post(
                        CHATURL,
                        headers={"Authorization": "Bearer {0}".format(self.APIKEY)},
                        json={
                            "model": CHATMODEL,
                            "messages": self.conversation
                        }
                    )
                    
                    response_data = response.json()
                    if "choices" in response_data and len(response_data["choices"]) > 0:
                        assistant_reply = response_data["choices"][0]["message"]["content"]
                        self.conversation.append({"role": "assistant", "content": assistant_reply})
                    else:
                        print("Unexpected response format from follow-up request: {0}".format(str(response_data)[:100]))
                
                except Exception as e:
                    print("Error in follow-up request: {0}".format(str(e)))
            
            else:
                # No tool was called, just add the reply
                self.conversation.append({"role": "assistant", "content": full_reply})
            
            return "done"
        
        except Exception as e:
            print("Error in chat_with_gpt_stream_behaviors: {0}".format(str(e)))
            try:
                self.stop_rotate_eyes_thread()
            except:
                pass
            return "done"

    def chat_with_gpt(self, message):
        """
        Non-streaming chat with ChatGPT.
        Filters message, appends to conversation, sends single request to chat API.
        Appends assistant reply to conversation. Returns the reply text.
        """
        filtered_message = self.filter_text(message)
        greetings = "Start by calling out my name, Shreyas Desai"
        self.conversation.append({"role": "user", "content": greetings+filtered_message})
        
        try:
            response = requests.post(
                CHATURL,
                headers={"Authorization": "Bearer {0}".format(self.APIKEY)},
                json={"model": CHATMODEL, "messages": self.conversation}
            )
            assistant_reply = response.json()["choices"][0]["message"]["content"]
            self.conversation.append({"role": "assistant", "content": assistant_reply})
            return assistant_reply
        except Exception as e:
            print("Error in chat_with_gpt: {0}".format(str(e)))
            return "Sorry, I encountered an error."
        


    def transcribe_audio_file(self, file_path):
        """
        Transcribe an audio file to text using the transcription API (e.g., Whisper).
        Sends file to TRANSCRIPTIONURL. Returns the response object (or error placeholder).
        Handles request exceptions.
        """
        try:
            with open(file_path, 'rb') as audio_file:
                response = requests.post(
                    TRANSCRIPTIONURL,
                    headers={"Authorization": "Bearer {0}".format(self.APIKEY)},
                    files={"file": audio_file},
                    data={"model": TRANSCRIPTIONMODEL}
                )
            return response
        except Exception as e:
            print("Error transcribing audio: {0}".format(str(e)))
            return None
        
# Example usage:

if __name__ == "__main__":

    from recordAudio4 import manageAudio
    
    chatGPT_Interact = chatGPTInteract(APIKEY=API_KEY)
    manage_audio = manageAudio()
    

    # Initial greeting to get the conversation started
    chatGPT_Interact.chat_with_gpt("Can you switch to spicy mode?")
    
    # Record an audio file
    manage_audio.ambient_sound_check()
    file_path = manage_audio.record_audio()

    # Perform transcription
    transcription_response = chatGPT_Interact.transcribe_audio_file(file_path)

    #output the response
    if transcription_response:
        transcription_text = transcription_response.text
        #print("API Response:" + transcription_text)
        chatbot_response = chatGPT_Interact.chat_with_gpt(transcription_text)
        print(chatbot_response.encode('utf-8'))
    else:
        print("API request failed.")

    #delete file and print the response
    # is_audio_file_deleted = str(manage_audio.delete_file(file_path))
    # print("audio deleted? - " + is_audio_file_deleted)
    #print("preprompt? - " + ALLPREPROMPT )

