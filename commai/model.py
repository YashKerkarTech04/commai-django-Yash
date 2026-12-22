from transformers import T5Tokenizer, T5ForConditionalGeneration
import torch
import torchvision.transforms as transforms
from PIL import Image
import torch.nn as nn
import torch.nn.functional as F
from sklearn.metrics.pairwise import cosine_similarity
import pickle
import pandas as pd
import os
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")  
client = Groq(api_key=GROQ_API_KEY)
MODEL_NAME = "openai/gpt-oss-20b"

def commai_summarys(text):
    try:
        response = client.chat.completions.create(
            model=MODEL_NAME,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are CommAI's summary generator. Summarize the given "
                        "conversation in a simple, user-friendly way. Make it engaging "
                        "and easy to understand, and highlight key points clearly."
                    )
                },
                {
                    "role": "user",
                    "content": text
                }
            ]
        )

        summary = response.choices[0].message.content

        if summary:
            return summary
        
        return "Summary generation failed."

    except Exception as e:
        print("Groq Summary Error:", e)
        return "Summary unavailable (Groq quota exceeded)."
    
    
def predict_emotion(*args, **kwargs):
    return "Emotion Detection Disabled"

def recommend_courses(*args, **kwargs):
    return []