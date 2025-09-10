import streamlit as st
#from auth import Auth  # authentication 
import google.generativeai as ai
import fitz  # PyMuPDF
from datetime import datetime
import base64
import os
import tempfile
from PIL import Image
from io import BytesIO
import speech_recognition as sr
import pyaudio
import wave
import threading
import warnings
import requests
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import tool
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from langchain.tools.render import format_tool_to_openai_function
from gtts import gTTS
import pygame
from io import BytesIO

# Suppress warnings
warnings.filterwarnings('ignore')

# Initialize Authentication
#auth = Auth()

# API Keys (Replace with your actual keys)
GOOGLE_API_KEY = "AIzaSyARh4MftAstjERXqDQME-5WLlKjIcdWEV0"
OPENWEATHER_API_KEY = "b4ebac289caf932a47a4f590b5a9363f"
AVIATIONSTACK_API_KEY = "2c59bb28e66f1992e926f6f03a3a590c"

# Configure API keys
api_key = os.getenv("GOOGLE_API_KEY", GOOGLE_API_KEY)
weather_api_key = os.getenv("OPENWEATHER_API_KEY", OPENWEATHER_API_KEY)
aviationstack_api_key = os.getenv("AVIATIONSTACK_API_KEY", AVIATIONSTACK_API_KEY)

# Initialize AI
ai.configure(api_key=api_key)
model = ai.GenerativeModel('models/gemini-2.5-flash')
llm = ChatGoogleGenerativeAI(model="models/gemini-2.5-flash", google_api_key=api_key)

# Weather Tool
@tool
def get_weather(location: str) -> str:
    """Get the current weather for a given city or location."""
    try:
        url = f"http://api.openweathermap.org/data/2.5/weather?q={location}&appid={weather_api_key}&units=metric"
        response = requests.get(url)
        data = response.json()
        
        if response.status_code == 200:
            weather_desc = data['weather'][0]['description']
            temp = data['main']['temp']
            humidity = data['main']['humidity']
            wind_speed = data['wind']['speed']
            feels_like = data['main']['feels_like']
            
            return f"Current weather in {location}:\n" \
                   f"- Condition: {weather_desc}\n" \
                   f"- Temperature: {temp}°C\n" \
                   f"- Feels like: {feels_like}°C\n" \
                   f"- Humidity: {humidity}%\n" \
                   f"- Wind Speed: {wind_speed} m/s"
        else:
            return f"Error getting weather: {data.get('message', 'Unknown error')}"
    except Exception as e:
        return f"Error: {str(e)}"

# Flight Tracking Tool
@tool
def track_flight(flight_number: str) -> str:
    """Get real-time flight information for a given flight number."""
    try:
        url = f"http://api.aviationstack.com/v1/flights?access_key={aviationstack_api_key}&flight_iata={flight_number}"
        response = requests.get(url)
        data = response.json()
        
        if response.status_code == 200 and data.get('data'):
            flight_data = data['data'][0]
            
            flight_info = {
                "Flight Number": flight_data.get('flight', {}).get('iata', 'N/A'),
                "Departure Airport": flight_data.get('departure', {}).get('airport', 'N/A'),
                "Departure Terminal": flight_data.get('departure', {}).get('terminal', 'N/A'),
                "Departure Scheduled Time": flight_data.get('departure', {}).get('scheduled', 'N/A'),
                "Arrival Airport": flight_data.get('arrival', {}).get('airport', 'N/A'),
                "Arrival Terminal": flight_data.get('arrival', {}).get('terminal', 'N/A'),
                "Arrival Scheduled Time": flight_data.get('arrival', {}).get('scheduled', 'N/A'),
                "Flight Status": flight_data.get('flight_status', 'N/A')
            }
            
            response_text = "Flight Tracking Information:\n"
            for key, value in flight_info.items():
                response_text += f"- {key}: {value}\n"
            
            return response_text
        else:
            return f"Error finding flight information: {data.get('error', {}).get('message', 'Unknown error')}"
    except Exception as e:
        return f"Error tracking flight: {str(e)}"

# Create agent prompts and executors
weather_template = """Answer the following questions as best you can. You have access to the following tools:

{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original question

Begin!

Question: {input}
{agent_scratchpad}"""

flight_template = """Answer the following questions as best you can. You have access to the following tools:

{tools}

Use the following format:

Question: the input question you must answer
Thought: you should always think about what to do
Action: the action to take, should be one of [{tool_names}]
Action Input: the input to the action
Observation: the result of the action
... (this Thought/Action/Action Input/Observation can repeat N times)
Thought: I now know the final answer
Final Answer: the final answer to the original question

Begin!

Question: {input}
{agent_scratchpad}"""

weather_prompt = PromptTemplate.from_template(weather_template)
flight_prompt = PromptTemplate.from_template(flight_template)

weather_tools = [get_weather]
flight_tools = [track_flight]

weather_agent = create_react_agent(llm, weather_tools, weather_prompt)
flight_agent = create_react_agent(llm, flight_tools, flight_prompt)

weather_agent_executor = AgentExecutor(agent=weather_agent, tools=weather_tools)
flight_agent_executor = AgentExecutor(agent=flight_agent, tools=flight_tools)

# Initialize pygame mixer for audio
pygame.mixer.init()

# Text-to-Speech function
def text_to_speech(text, lang='en'):
    try:
        mp3_fp = BytesIO()
        tts = gTTS(text=text, lang=lang, slow=False)
        tts.write_to_fp(mp3_fp)
        mp3_fp.seek(0)
        pygame.mixer.music.load(mp3_fp)
        pygame.mixer.music.play()
        return True
    except Exception as e:
        st.error(f"Error in text-to-speech conversion: {str(e)}")
        return False

# Mood Suggestions
MOOD_SUGGESTIONS = {
    "happy": "That's great! Keep spreading positivity.",
    "anxious": "Take a few deep breaths or go for a short walk.",
    "tired": "Get some rest or hydrate yourself.",
    "excited": "Channel that energy into something creative!",
    "stressed": "Consider meditation or listening to calming music."
}

# Supported TTS languages
TTS_LANGUAGES = {
    "English": "en", "Spanish": "es", "French": "fr", 
    "German": "de", "Italian": "it", "Portuguese": "pt", 
    "Russian": "ru", "Japanese": "ja", "Chinese": "zh-CN", 
    "Hindi": "hi"
}

# Voice Recorder Class
class VoiceRecorder:
    def __init__(self):
        self.audio = pyaudio.PyAudio()
        self.frames = []
        self.stream = None
        self.is_recording = False

    def start_recording(self):
        self.frames = []
        self.is_recording = True

        def record():
            self.stream = self.audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=44100,
                input=True,
                frames_per_buffer=1024
            )

            while self.is_recording:
                data = self.stream.read(1024)
                self.frames.append(data)

        self.record_thread = threading.Thread(target=record)
        self.record_thread.start()

    def stop_recording(self):
        self.is_recording = False
        if self.stream:
            self.stream.stop_stream()
            self.stream.close()

        if hasattr(self, 'record_thread'):
            self.record_thread.join()

        with tempfile.NamedTemporaryFile(delete=False, suffix='.wav') as temp_audio:
            wf = wave.open(temp_audio.name, 'wb')
            wf.setnchannels(1)
            wf.setsampwidth(self.audio.get_sample_size(pyaudio.paInt16))
            wf.setframerate(44100)
            wf.writeframes(b''.join(self.frames))
            wf.close()
            return temp_audio.name

# Process Voice Command
def process_voice_command(audio_file_path):
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(audio_file_path) as source:
            audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data)
            return text
    except Exception as e:
        return f"Error processing voice: {str(e)}"

# Helper Function to Download Histories
def download_all_histories():
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    all_histories = []
    
    # Add histories for each tool
    history_sections = [
        ("CHAT INTERFACE", st.session_state.chat_interface_history),
        ("PDF CHAT", st.session_state.pdf_chat_history),
        ("VOICE ASSISTANT", st.session_state.voice_assistant_history),
        ("WEATHER ASSISTANT", st.session_state.weather_chat_history),
        ("FLIGHT TRACKER", st.session_state.flight_tracking_history)
    ]
    
    for section_name, history in history_sections:
        if history:
            all_histories.append(f"\n\n=== {section_name} HISTORY ===\n")
            all_histories.extend([f"[{role}] {content}" for role, content in history])
    
    all_text = "\n".join(all_histories)
    
    b64 = base64.b64encode(all_text.encode()).decode()
    filename = f"all_chat_histories_{timestamp}.txt"
    href = f'<a href="data:text/plain;base64,{b64}" download="{filename}">Download All Chat Histories</a>'
    return href

# Helper Function to Display Messages
def display_message(role, content):
    if role == "human":
        st.chat_message("human").write(content)
    else:
        message_container = st.chat_message("ai")
        message_container.write(content)
        
        # Add a "Speak" button if TTS is enabled
        if st.session_state.tts_enabled and role == "ai":
            if message_container.button("🔊 Speak", key=f"speak_{hash(content)}"):
                text_to_speech(content, st.session_state.tts_language)

# Authentication Pages
#def login_signup_page():
    # st.title("Welcome to AI Multi-Tool Application")
    
    # tab1, tab2 = st.tabs(["Login", "Sign Up"])
    
    # with tab1:
    #     st.header("Login")
    #     login_username = st.text_input("Username", key="login_username")
    #     login_password = st.text_input("Password", type="password", key="login_password")
        
    #     if st.button("Login"):
    #         success, message = auth.login_user(login_username, login_password)
    #         if success:
    #             st.success(message)
    #             st.rerun()
    #         else:
    #             st.error(message)
    
    # with tab2:
    #     st.header("Sign Up")
    #     signup_username = st.text_input("Username", key="signup_username")
    #     signup_password = st.text_input("Password", type="password", key="signup_password")
    #     signup_email = st.text_input("Email", key="signup_email")
        
    #     if st.button("Sign Up"):
    #         success, message = auth.signup_user(signup_username, signup_password, signup_email)
    #         if success:
    #             st.success(message)
    #             st.info("Please login with your new account")
    #         else:
    #             st.error(message)

# Main Application
def main_application():
    st.title(f"AI Multi-Tool Application - Welcome, {st.session_state.username}!")



    # Sidebar Configuration
    with st.sidebar:
        st.header("Settings")

        # Logout button
        # if st.button("Logout"):
        #     auth.logout_user()
        #     st.rerun()

        # Text-to-Speech Settings
        st.subheader("Text-to-Speech Settings")
        st.session_state.tts_enabled = st.toggle("Enable Text-to-Speech", st.session_state.tts_enabled)
        
        if st.session_state.tts_enabled:
            selected_language = st.selectbox(
                "Select TTS Language",
                options=list(TTS_LANGUAGES.keys()),
                index=list(TTS_LANGUAGES.values()).index(st.session_state.tts_language) if st.session_state.tts_language in TTS_LANGUAGES.values() else 0
            )
            st.session_state.tts_language = TTS_LANGUAGES[selected_language]

        # History Management
        st.subheader("History Management")
        
        # Clear Chat History Button
        if st.button("Clear All Histories"):
            st.session_state.chat_interface_history = []
            st.session_state.pdf_chat_history = []
            st.session_state.voice_assistant_history = []
            st.session_state.weather_chat_history = []
            st.session_state.flight_tracking_history = []
            st.session_state.mood = None
            st.session_state.pdf_chat_data = ""
            st.success("All histories cleared!")

        # Combined Download Button
        if st.button("Download All Histories"):
            histories = [
                st.session_state.chat_interface_history,
                st.session_state.pdf_chat_history,
                st.session_state.voice_assistant_history,
                st.session_state.weather_chat_history,
                st.session_state.flight_tracking_history
            ]
            if any(histories):
                st.markdown(download_all_histories(), unsafe_allow_html=True)
            else:
                st.warning("No history data available to download.")

        # Mood Check-in
        st.header("Mood Check-in")
        mood = st.selectbox("How are you feeling today?", 
                             ["Select your mood", "happy", "anxious", "tired", "excited", "stressed"])
        if mood != "Select your mood" and mood != st.session_state.mood:
            st.session_state.mood = mood
            st.success(f"You selected: {mood}.{MOOD_SUGGESTIONS[mood]}")
            if st.session_state.tts_enabled:
                if st.button("🔊 Speak Mood Suggestion"):
                    text_to_speech(f"{MOOD_SUGGESTIONS[mood]}", st.session_state.tts_language)

        # Tool Selection
        tool_choice = st.radio("Choose a Tool:", [
            "Chat Interface", 
            "PDF Analysis", 
            "Image Analysis", 
            "Voice Assistant", 
            "Weather Assistant", 
            "Flight Tracker"
        ])

    # Chat Interface Tool
    if tool_choice == "Chat Interface":
        st.header("Chat Interface")

        # Display Chat History
        for role, content in st.session_state.chat_interface_history:
            display_message(role, content)

        # User Input for Chat
        user_input = st.chat_input("Type your message here...")
        if user_input:
            # Display User Message
            display_message("human", user_input)
            st.session_state.chat_interface_history.append(("human", user_input))

            # Generate AI Response
            with st.spinner("Generating Response..."):
                try:
                    response = st.session_state.chatbot.send_message(user_input)
                    ai_response = response.text if response.text else "I'm not sure how to respond to that."
                except Exception as e:
                    ai_response = f"An error occurred: {str(e)}"

            # Display AI Response
            display_message("ai", ai_response)
            st.session_state.chat_interface_history.append(("ai", ai_response))

    # PDF Analysis Tool
    elif tool_choice == "PDF Analysis":
        st.header("PDF Analysis")
        uploaded_pdf = st.file_uploader("Upload PDF", type=['pdf'])

        if uploaded_pdf:
            with st.spinner("Analyzing PDF..."):
                try:
                    # Handling the uploaded PDF
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as temp_pdf:
                        temp_pdf.write(uploaded_pdf.read())
                        temp_pdf_path = temp_pdf.name

                    # Extract text from the PDF
                    doc = fitz.open(temp_pdf_path)
                    pdf_text = ""
                    for page in doc:
                        pdf_text += page.get_text()
                    doc.close()

                    # Store the extracted PDF data
                    st.session_state.pdf_chat_data = pdf_text
                    st.success("PDF loaded. You can now chat with it.")
                    
                    # Display extracted text
                    st.subheader("Extracted Text:")
                    with st.expander("Show Text Content"):
                        st.text(pdf_text[:2000])

                    # PDF chat interface
                    user_query = st.chat_input("Ask a question about the PDF...")
                    if user_query:
                        display_message("human", user_query)
                        st.session_state.pdf_chat_history.append(("human", user_query))

                        with st.spinner("Generating response..."):
                            try:
                                pdf_chat_prompt = f"Based on this document: {st.session_state.pdf_chat_data[:8000]}, answer the following question: {user_query}"
                                pdf_response = st.session_state.chatbot.send_message(pdf_chat_prompt)
                                pdf_response_text = pdf_response.text if pdf_response.text else "I'm not sure how to respond to that."
                            except Exception as e:
                                pdf_response_text = f"An error occurred: {str(e)}"

                        display_message("ai", pdf_response_text)
                        st.session_state.pdf_chat_history.append(("ai", pdf_response_text))

                except Exception as e:
                    st.error(f"Error processing PDF: {str(e)}")

        # Display PDF Chat History
        st.subheader("PDF Chat History")
        for role, content in st.session_state.pdf_chat_history:
            display_message(role, content)

    # Image Analysis Tool
    elif tool_choice == "Image Analysis":
        st.header("Image Analysis")
        uploaded_image = st.file_uploader("Upload image", type=['png', 'jpg', 'jpeg'])
        if uploaded_image:
            st.image(uploaded_image)
            with st.spinner("Analyzing image..."):
                try:
                    response = st.session_state.chatbot.send_message(f"Analyze this image.")
                    analysis_response = response.text if response.text else "Could not analyze image."
                    st.write(analysis_response)
                    
                    # Add speak button for image analysis
                    if st.session_state.tts_enabled:
                        if st.button("🔊 Speak Analysis"):
                            text_to_speech(analysis_response, st.session_state.tts_language)
                except Exception as e:
                    st.error(f"Error: {str(e)}")

    # Voice Assistant Tool
    elif tool_choice == "Voice Assistant":
        st.header("Voice Assistant")

        # Initialize voice recorder
        if "voice_recorder" not in st.session_state:
            st.session_state.voice_recorder = VoiceRecorder()

        col1, col2 = st.columns(2)

        with col1:
            if not st.session_state.recording:
                if st.button("🎧 Start Listening"):
                    st.session_state.recording = True
                    st.session_state.voice_recorder.start_recording()
                    st.rerun()
            else:
                if st.button("⏹️ Stop Listening"):
                    st.session_state.recording = False
                    audio_file_path = st.session_state.voice_recorder.stop_recording()

                    with st.spinner("Processing voice command..."):
                        command = process_voice_command(audio_file_path)
                        st.success(f"You said: {command}")

                        response = st.session_state.chatbot.send_message(command)
                        response_text = response.text if response.text else "Could not generate response."
                        st.write("AI Response:", response_text)
                        
                        # Automatically speak the response if TTS is enabled
                        if st.session_state.tts_enabled:
                            text_to_speech(response_text, st.session_state.tts_language)

                        st.session_state.voice_assistant_history.append(("human", command))
                        st.session_state.voice_assistant_history.append(("ai", response_text))

                    st.rerun()

        with col2:
            if st.session_state.recording:
                st.markdown("🔴 Recording...")

        # Display Voice Assistant History
        st.subheader("Voice Assistant History")
        for role, content in st.session_state.voice_assistant_history:
            display_message(role, content)

    # Weather Assistant Tool
    elif tool_choice == "Weather Assistant":
        st.header("Weather Assistant")
        
        # Check if OpenWeather API key is configured
        if not weather_api_key:
            st.error("Please configure your OpenWeather API key to use the Weather Assistant.")
            st.info("You can get an API key from: https://openweathermap.org/api")
            return
            
        # Display Weather Chat History
        for role, content in st.session_state.weather_chat_history:
            display_message(role, content)

        # User Input for Weather Queries
        user_input = st.chat_input("Ask about the weather (e.g., 'What's the weather in London?')")
        if user_input:
            # Display User Message
            display_message("human", user_input)
            st.session_state.weather_chat_history.append(("human", user_input))

            # Generate Weather Response using LangChain Agent
            with st.spinner("Getting weather information..."):
                try:
                    response = weather_agent_executor.invoke({"input": user_input})
                    weather_response = response.get("output", "I couldn't get the weather information.")
                except Exception as e:
                    weather_response = f"An error occurred: {str(e)}"

            # Display Weather Response
            display_message("ai", weather_response)
            st.session_state.weather_chat_history.append(("ai", weather_response))

    # Flight Tracker Tool
    elif tool_choice == "Flight Tracker":
        st.header("Flight Tracker")
        
        # Check if Aviationstack API key is configured
        if not aviationstack_api_key:
            st.error("Please configure your Aviationstack API key to use the Flight Tracker.")
            st.info("You can get an API key from: https://aviationstack.com/")
            return
            
        # Display Flight Tracking Chat History
        for role, content in st.session_state.flight_tracking_history:
            display_message(role, content)

        # User Input for Flight Tracking Queries
        user_input = st.chat_input("Enter a flight number to track (e.g., 'BA142')")
        if user_input:
            # Display User Message
            display_message("human", user_input)
            st.session_state.flight_tracking_history.append(("human", user_input))

            # Generate Flight Tracking Response using LangChain Agent
            with st.spinner("Retrieving flight information..."):
                try:
                    response = flight_agent_executor.invoke({"input": user_input})
                    flight_response = response.get("output", "I couldn't get the flight information.")
                except Exception as e:
                    flight_response = f"An error occurred: {str(e)}"

            # Display Flight Tracking Response
            display_message("ai", flight_response)
            st.session_state.flight_tracking_history.append(("ai", flight_response))

    # Footer
    st.markdown("---")
    st.markdown("AI Multi-Tool Application powered by Google Generative AI, OpenWeather, and Aviationstack")

# Main Function
def main():
    # Initialize session state variables if not already set
    if "chatbot" not in st.session_state:
        st.session_state.chatbot = model.start_chat(history=[])
    if "chat_interface_history" not in st.session_state:
        st.session_state.chat_interface_history = []
    if "pdf_chat_history" not in st.session_state:
        st.session_state.pdf_chat_history = []
    if "voice_assistant_history" not in st.session_state:
        st.session_state.voice_assistant_history = []
    if "weather_chat_history" not in st.session_state:
        st.session_state.weather_chat_history = []
    if "flight_tracking_history" not in st.session_state:
        st.session_state.flight_tracking_history = []
    if "recording" not in st.session_state:
        st.session_state.recording = False
    if "mood" not in st.session_state:
        st.session_state.mood = None
    if "pdf_chat_data" not in st.session_state:
        st.session_state.pdf_chat_data = ""
    if "tts_enabled" not in st.session_state:
        st.session_state.tts_enabled = False
    if "tts_language" not in st.session_state:
        st.session_state.tts_language = "en"

    # Check authentication status
    # if not auth.is_authenticated():
    #     login_signup_page()
    # else:
    #     main_application()

# Run the application
if __name__ == "__main__":
    main()