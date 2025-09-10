import streamlit as st
import google.generativeai as genai
import requests
from datetime import datetime, timedelta
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain.agents import tool
from langchain.agents import AgentExecutor, create_react_agent
from langchain_core.prompts import PromptTemplate
from middleware.auth_middleware import AuthMiddleware
from components.auth_ui import render_login_signup, render_logout_button
from config.db_config import init_db
import speech_recognition as sr
import pyaudio
import wave
import threading
import warnings
import pygame
from gtts import gTTS
from io import BytesIO
import tempfile
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from streamlit_option_menu import option_menu
from streamlit_calendar import calendar
import uuid

# Import new services
from services.history_service import HistoryService
from services.calendar_service import CalendarService
from services.dataset_service import DatasetService
from services.analytics_service import AnalyticsService

# Try to import model training service, make it optional
try:
    from services.model_training_service import ModelTrainingService
    MODEL_TRAINING_AVAILABLE = True
except ImportError as e:
    print(f"Model training service not available: {e}")
    ModelTrainingService = None
    MODEL_TRAINING_AVAILABLE = False
from config.db_config import get_db_connection

# Suppress warnings
warnings.filterwarnings('ignore')

# Initialize pygame mixer for audio
pygame.mixer.init()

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

# Initialize database
init_db()

# API Keys
WEATHER_API_KEY = "b4ebac289caf932a47a4f590b5a9363f"
FLIGHT_API_KEY = "2c59bb28e66f1992e926f6f03a3a590c"
NEWS_API_KEY = "9b284ff287b24a45a15bbf2bcf1172aa"
GOOGLE_API_KEY = "AIzaSyARh4MftAstjERXqDQME-5WLlKjIcdWEV0"

# Initialize Authentication
auth = AuthMiddleware()

# Initialize Services
history_service = HistoryService()
calendar_service = CalendarService()
dataset_service = DatasetService()
analytics_service = AnalyticsService()

# Initialize model training service if available
if MODEL_TRAINING_AVAILABLE:
    model_training_service = ModelTrainingService()
else:
    model_training_service = None

# Initialize AI
llm = ChatGoogleGenerativeAI(model="models/gemini-2.5-flash", google_api_key=GOOGLE_API_KEY)

# Configure page
st.set_page_config(
    page_title="AI Assistant",
    page_icon="🤖",
    layout="wide"
)

# Configure Gemini API
genai.configure(api_key=GOOGLE_API_KEY)
model = genai.GenerativeModel('models/gemini-2.5-flash')  

# Flight Tracking Tool
@tool
def track_flight(flight_number: str) -> str:
    """Get real-time flight information for a given flight number."""
    try:
        url = f"http://api.aviationstack.com/v1/flights?access_key={FLIGHT_API_KEY}&flight_iata={flight_number}"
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

# Flight tracking prompt template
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

flight_prompt = PromptTemplate.from_template(flight_template)
flight_tools = [track_flight]
flight_agent = create_react_agent(llm, flight_tools, flight_prompt)
flight_agent_executor = AgentExecutor(agent=flight_agent, tools=flight_tools)

def get_gemini_response(question):
    """Get response from Gemini AI"""
    try:
        response = model.generate_content(question)
        return response.text
    except Exception as e:
        return f"Error: {str(e)}"

# Helper function to get user ID
def get_user_id():
    """Get current user ID from database"""
    username = auth.get_current_user()
    if not username:
        return None
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT id FROM users WHERE username = ?', (username,))
    result = cursor.fetchone()
    conn.close()
    return result[0] if result else None

# Helper function to save conversation
def save_conversation(role: str, content: str, feature_type: str = None):
    """Save conversation to history"""
    user_id = get_user_id()
    if user_id:
        session_id = st.session_state.get('session_id', str(uuid.uuid4()))
        if 'session_id' not in st.session_state:
            st.session_state.session_id = session_id
        history_service.save_conversation(user_id, session_id, role, content, feature_type)

# Main Application
def main_application():
    # Initialize chat history
    if "messages" not in st.session_state:
        st.session_state.messages = []

    # Initialize session states
    if "flight_tracking_history" not in st.session_state:
        st.session_state.flight_tracking_history = []
    if "voice_assistant_history" not in st.session_state:
        st.session_state.voice_assistant_history = []
    if "recording" not in st.session_state:
        st.session_state.recording = False
    if "voice_recorder" not in st.session_state:
        st.session_state.voice_recorder = VoiceRecorder()
    if "tts_enabled" not in st.session_state:
        st.session_state.tts_enabled = True
    if "tts_language" not in st.session_state:
        st.session_state.tts_language = "en"

    st.title(f"🤖 AI Assistant - Welcome, {auth.get_current_user()}!")

    # Main navigation using option_menu
    selected = option_menu(
        menu_title=None,
        options=["Chat", "History", "Calendar", "Datasets", "Model Training", "Analytics", "Weather", "News", "Flight Tracker", "Voice Assistant"],
        icons=["chat-dots", "clock-history", "calendar3", "database", "cpu", "graph-up", "cloud-sun", "newspaper", "airplane", "mic"],
        menu_icon="cast",
        default_index=0,
        orientation="horizontal",
        styles={
            "container": {"padding": "0!important", "background-color": "#fafafa"},
            "icon": {"color": "orange", "font-size": "25px"},
            "nav-link": {"font-size": "16px", "text-align": "center", "margin": "0px", "--hover-color": "#eee"},
            "nav-link-selected": {"background-color": "#02ab21"},
        }
    )

    # Sidebar for logout
    with st.sidebar:
        render_logout_button()

    if selected == "Chat":
        # Display chat messages from history
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        # Accept user input
        if prompt := st.chat_input("What would you like to know?"):
            # Add user message to chat history
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            # Get AI response
            with st.chat_message("assistant"):
                response = get_gemini_response(prompt)
                st.markdown(response)
                
            # Add assistant response to chat history
            st.session_state.messages.append({"role": "assistant", "content": response})
            
            # Save to database
            save_conversation("user", prompt, "Chat")
            save_conversation("assistant", response, "Chat")

    elif selected == "History":
        st.header("📚 Conversation History")
        
        user_id = get_user_id()
        if user_id:
            # Search functionality
            col1, col2 = st.columns([3, 1])
            with col1:
                search_term = st.text_input("Search conversations:", placeholder="Enter keywords to search...")
            with col2:
                search_button = st.button("🔍 Search")
            
            # Filter options
            col1, col2, col3 = st.columns(3)
            with col1:
                feature_filter = st.selectbox("Filter by feature:", ["All", "Chat", "Weather", "News", "Flight Tracker", "Voice Assistant"])
            with col2:
                limit = st.selectbox("Show last:", [50, 100, 200, 500])
            with col3:
                if st.button("📊 View Statistics"):
                    stats = history_service.get_user_stats(user_id)
                    st.json(stats)
            
            # Display conversations
            if search_term and search_button:
                conversations = history_service.search_conversations(user_id, search_term, limit)
                st.subheader(f"Search Results for: '{search_term}'")
            else:
                feature_type = None if feature_filter == "All" else feature_filter
                conversations = history_service.get_conversation_history(user_id, feature_type=feature_type, limit=limit)
                st.subheader(f"Recent Conversations ({len(conversations)} found)")
            
            # Display conversation history
            for conv in conversations:
                with st.expander(f"{conv['role'].title()} - {conv['timestamp']} ({conv.get('feature_type', 'Unknown')})"):
                    st.write(conv['content'])
                    if st.button(f"🗑️ Delete", key=f"delete_{conv['id']}"):
                        history_service.delete_conversation(conv['id'], user_id)
                        st.rerun()
        else:
            st.error("Unable to load user data")

    elif selected == "Calendar":
        st.header("📅 Calendar & Reminders")
        
        user_id = get_user_id()
        if user_id:
            # Calendar view
            col1, col2 = st.columns([2, 1])
            
            with col1:
                st.subheader("Calendar View")
                # Get events for current month
                now = datetime.now()
                start_of_month = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
                end_of_month = (start_of_month + timedelta(days=32)).replace(day=1) - timedelta(days=1)
                
                events = calendar_service.get_events(user_id, start_of_month, end_of_month)
                
                # Display events
                for event in events:
                    with st.container():
                        st.write(f"**{event['title']}**")
                        st.write(f"📅 {event['start_time']}")
                        if event['description']:
                            st.write(f"📝 {event['description']}")
                        if event['is_reminder']:
                            st.write("🔔 Reminder")
                        st.divider()
            
            with col2:
                st.subheader("Add New Event")
                with st.form("add_event"):
                    title = st.text_input("Event Title")
                    description = st.text_area("Description")
                    start_time = st.datetime_input("Start Time", value=datetime.now())
                    end_time = st.datetime_input("End Time", value=datetime.now() + timedelta(hours=1))
                    is_reminder = st.checkbox("Set as Reminder")
                    reminder_time = None
                    if is_reminder:
                        reminder_time = st.datetime_input("Reminder Time", value=start_time - timedelta(hours=1))
                    
                    if st.form_submit_button("Add Event"):
                        if title:
                            calendar_service.create_event(
                                user_id, title, description, start_time, end_time, is_reminder, reminder_time
                            )
                            st.success("Event added successfully!")
                            st.rerun()
                        else:
                            st.error("Please enter an event title")
                
                # Upcoming reminders
                st.subheader("Upcoming Reminders")
                reminders = calendar_service.get_reminders(user_id)
                for reminder in reminders[:5]:  # Show next 5 reminders
                    st.write(f"🔔 {reminder['title']}")
                    st.write(f"⏰ {reminder['reminder_time']}")
        else:
            st.error("Unable to load user data")

    elif selected == "Datasets":
        st.header("📊 Dataset Management")
        
        user_id = get_user_id()
        if user_id:
            # Upload new dataset
            st.subheader("Upload New Dataset")
            uploaded_file = st.file_uploader("Choose a file", type=['csv', 'xlsx', 'json', 'parquet'])
            
            if uploaded_file:
                col1, col2 = st.columns(2)
                with col1:
                    dataset_name = st.text_input("Dataset Name", value=uploaded_file.name)
                with col2:
                    data_type = st.selectbox("Data Type", ["csv", "xlsx", "json", "parquet"])
                
                description = st.text_area("Description")
                
                if st.button("Upload Dataset"):
                    # Save file
                    import os
                    os.makedirs("datasets", exist_ok=True)
                    file_path = f"datasets/{user_id}_{uploaded_file.name}"
                    with open(file_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())
                    
                    # Register in database
                    dataset_id = dataset_service.upload_dataset(
                        user_id, dataset_name, description, file_path, data_type
                    )
                    st.success(f"Dataset uploaded successfully! ID: {dataset_id}")
                    st.rerun()
            
            # Create sample datasets
            if st.button("Create Sample Datasets"):
                dataset_service.create_sample_datasets(user_id)
                st.success("Sample datasets created!")
                st.rerun()
            
            # Display existing datasets
            st.subheader("Your Datasets")
            datasets = dataset_service.get_datasets(user_id)
            
            for dataset in datasets:
                with st.expander(f"{dataset['name']} ({dataset['data_type']})"):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.write(f"**Size:** {dataset['size']} bytes")
                    with col2:
                        st.write(f"**Type:** {dataset['data_type']}")
                    with col3:
                        st.write(f"**Created:** {dataset['created_at']}")
                    
                    st.write(f"**Description:** {dataset['description']}")
                    
                    if st.button(f"View Details", key=f"view_{dataset['id']}"):
                        info = dataset_service.get_dataset_info(dataset['id'], user_id)
                        if info:
                            st.json(info)
                    
                    if st.button(f"Delete", key=f"delete_{dataset['id']}"):
                        dataset_service.delete_dataset(dataset['id'], user_id)
                        st.rerun()
        else:
            st.error("Unable to load user data")

    elif selected == "Model Training":
        st.header("🤖 Model Training")
        
        if not MODEL_TRAINING_AVAILABLE:
            st.warning("⚠️ Model Training feature is not available. Some required packages could not be installed.")
            st.info("To enable model training, please install the required packages manually:")
            st.code("pip install transformers torch datasets scikit-learn")
            return
        
        user_id = get_user_id()
        if user_id:
            # Training options
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Train New Model")
                
                # Get available datasets
                datasets = dataset_service.get_datasets(user_id)
                if datasets:
                    dataset_options = {f"{d['name']} (ID: {d['id']})": d['id'] for d in datasets}
                    selected_dataset = st.selectbox("Select Dataset", list(dataset_options.keys()))
                    dataset_id = dataset_options[selected_dataset]
                    
                    model_type = st.selectbox("Model Type", ["Sentiment Analysis", "Text Classification"])
                    model_name = st.selectbox("Base Model", ["distilbert-base-uncased", "bert-base-uncased", "roberta-base"])
                    
                    if model_type == "Text Classification":
                        # Get dataset info to show columns
                        dataset_info = dataset_service.get_dataset_info(dataset_id, user_id)
                        if dataset_info and 'columns' in dataset_info:
                            target_column = st.selectbox("Target Column", dataset_info['columns'])
                        else:
                            target_column = st.text_input("Target Column Name")
                    
                    if st.button("Start Training"):
                        with st.spinner("Training model..."):
                            if model_type == "Sentiment Analysis":
                                result = model_training_service.train_sentiment_model(user_id, dataset_id, model_name)
                            else:
                                result = model_training_service.train_classification_model(user_id, dataset_id, target_column, model_name)
                            
                            if result["status"] == "success":
                                st.success("Model trained successfully!")
                                st.json(result)
                            else:
                                st.error(f"Training failed: {result['message']}")
                else:
                    st.warning("No datasets available. Please upload a dataset first.")
            
            with col2:
                st.subheader("Training History")
                training_history = model_training_service.get_training_history(user_id)
                
                for training in training_history:
                    with st.container():
                        status_color = "🟢" if training['training_status'] == 'completed' else "🔴"
                        st.write(f"{status_color} **{training['model_name']}**")
                        st.write(f"Dataset: {training['dataset_name']}")
                        st.write(f"Status: {training['training_status']}")
                        if training['accuracy_score']:
                            st.write(f"Accuracy: {training['accuracy_score']:.3f}")
                        if training['training_time']:
                            st.write(f"Time: {training['training_time']}s")
                        st.write(f"Date: {training['created_at']}")
                        st.divider()
        else:
            st.error("Unable to load user data")

    elif selected == "Analytics":
        st.header("📈 Analytics Dashboard")
        
        user_id = get_user_id()
        if user_id:
            # Dashboard summary
            summary = analytics_service.create_dashboard_summary(user_id)
            
            # Key metrics
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Total Conversations", summary['activity']['total_conversations'])
            with col2:
                st.metric("Calendar Events", summary['calendar']['total_events'])
            with col3:
                st.metric("Model Trainings", summary['training']['total_trainings'])
            with col4:
                st.metric("Success Rate", f"{summary['training']['success_rate']:.1%}")
            
            # Charts
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Activity Over Time")
                activity_chart = analytics_service.create_activity_chart(user_id)
                st.plotly_chart(activity_chart, use_container_width=True)
            
            with col2:
                st.subheader("Feature Usage")
                feature_chart = analytics_service.create_feature_usage_chart(user_id)
                st.plotly_chart(feature_chart, use_container_width=True)
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.subheader("Calendar Analytics")
                calendar_chart = analytics_service.create_calendar_analytics_chart(user_id)
                st.plotly_chart(calendar_chart, use_container_width=True)
            
            with col2:
                st.subheader("Model Training Performance")
                training_chart = analytics_service.create_training_analytics_chart(user_id)
                st.plotly_chart(training_chart, use_container_width=True)
        else:
            st.error("Unable to load user data")

    elif selected == "Weather":
        st.subheader("Weather Information")
        city = st.text_input("Enter city name:")
        if city and st.button("Get Weather"):
            try:
                url = f"http://api.openweathermap.org/data/2.5/weather?q={city}&appid={WEATHER_API_KEY}&units=metric"
                response = requests.get(url)
                data = response.json()
                
                if response.status_code == 200:
                    temp = data['main']['temp']
                    humidity = data['main']['humidity']
                    desc = data['weather'][0]['description']
                    
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Temperature", f"{temp}°C")
                    with col2:
                        
                        st.metric("Humidity", f"{humidity}%")
                    with col3:
                        st.metric("Conditions", desc.title())
                else:
                    st.error("City not found. Please check the spelling and try again.")
            except Exception as e:
                st.error(f"An error occurred: {str(e)}")

    elif selected == "News":
        st.subheader("Search News")
        
        search_query = st.text_input("Enter what you want to search:")
        
        if search_query and st.button("Search News"):
            try:
                # NewsAPI endpoint for everything search
                url = f"https://newsapi.org/v2/everything?q={search_query}&sortBy=publishedAt&apiKey={NEWS_API_KEY}"
                response = requests.get(url, verify=False)  # Disable SSL verification
                data = response.json()
                
                if response.status_code == 200 and data.get('articles'):
                    articles = data['articles']
                    
                    for i, article in enumerate(articles[:10], 1):  # Display top 10 articles
                        with st.container():
                            st.markdown(f"### {i}. {article.get('title', 'No title')}")
                            
                            # Create two columns for image and content
                            col1, col2 = st.columns([1, 2])
                            
                            with col1:
                                if article.get('urlToImage'):
                                    st.image(article['urlToImage'], use_column_width=True)
                            
                            with col2:
                                st.write(article.get('description', 'No description available'))
                                st.write(f"Source: {article.get('source', {}).get('name', 'Unknown')}")
                                st.write(f"Published: {article.get('publishedAt', 'No date')}")
                                if article.get('url'):
                                    st.markdown(f"[Read more]({article['url']})")
                            
                            st.divider()
                else:
                    st.error("No news articles found. Please try a different category or country.")
                    
            except Exception as e:
                st.error(f"An error occurred while fetching news: {str(e)}")

    elif selected == "Flight Tracker":
        st.subheader("Flight Tracker")
        
        # Check if Aviationstack API key is configured
        if not FLIGHT_API_KEY:
            st.error("Please configure your Aviationstack API key to use the Flight Tracker.")
            st.info("You can get an API key from: https://aviationstack.com/")
        else:
            # Display Flight Tracking History
            for role, content in st.session_state.flight_tracking_history:
                with st.chat_message(role):
                    st.markdown(content)

            # User Input for Flight Tracking Queries
            user_input = st.chat_input("Enter a flight number to track (e.g., 'BA142')")
            if user_input:
                # Display User Message
                with st.chat_message("user"):
                    st.markdown(user_input)
                st.session_state.flight_tracking_history.append(("user", user_input))

                # Generate Flight Tracking Response using LangChain Agent
                with st.spinner("Retrieving flight information..."):
                    try:
                        response = flight_agent_executor.invoke({"input": user_input})
                        flight_response = response.get("output", "I couldn't get the flight information.")
                    except Exception as e:
                        flight_response = f"An error occurred: {str(e)}"

                # Display Flight Tracking Response
                with st.chat_message("assistant"):
                    st.markdown(flight_response)
                st.session_state.flight_tracking_history.append(("assistant", flight_response))

    elif selected == "Voice Assistant":
        st.header("Voice Assistant")

        # Initialize voice recorder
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

                        try:
                            # Create a context-aware prompt
                            prompt = f"""You are a helpful voice assistant. Please respond to the following request: {command}
                            If the request is about weather, provide weather information.
                            If the request is about general knowledge, provide accurate information.
                            If the request is about calculations, perform the calculations.
                            If the request is unclear, ask for clarification.
                            Keep responses concise and natural."""

                            # Get response from Gemini
                            response = model.generate_content(prompt)
                            response_text = response.text if response.text else "Could not generate response."
                            
                            # Format the response for better readability
                            response_text = response_text.strip().replace('\n\n', '\n')
                            
                            st.write("AI Response:", response_text)
                            
                            # Automatically speak the response if TTS is enabled
                            if st.session_state.tts_enabled:
                                text_to_speech(response_text, st.session_state.tts_language)

                            st.session_state.voice_assistant_history.append(("user", command))
                            st.session_state.voice_assistant_history.append(("assistant", response_text))
                        except Exception as e:
                            error_msg = f"Error generating response: {str(e)}"
                            st.error(error_msg)
                            st.session_state.voice_assistant_history.append(("user", command))
                            st.session_state.voice_assistant_history.append(("assistant", error_msg))

                    st.rerun()

        with col2:
            if st.session_state.recording:
                st.markdown("🔴 Recording...")

            # TTS Settings
            st.subheader("Text-to-Speech Settings")
            st.session_state.tts_enabled = st.toggle("Enable Text-to-Speech", st.session_state.tts_enabled)
            if st.session_state.tts_enabled:
                st.session_state.tts_language = st.selectbox(
                    "Select Language",
                    ["en", "es", "fr", "de", "it", "pt", "ru", "ja", "zh-CN", "hi"],
                    index=0
                )

        # Display Voice Assistant History
        st.subheader("Voice Assistant History")
        for role, content in st.session_state.voice_assistant_history:
            with st.chat_message(role):
                st.markdown(content)
                if role == "assistant" and st.session_state.tts_enabled:
                    if st.button("🔊 Speak", key=f"speak_{hash(content)}"):
                        text_to_speech(content, st.session_state.tts_language)

# Run the application
if __name__ == "__main__":
    if not auth.is_authenticated():
        render_login_signup()
    else:
        main_application()