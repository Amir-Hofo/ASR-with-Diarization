import os
import re
import sys
import ast
import json
import time
import string
import shutil
import logging
from pathlib import Path
from dotenv import load_dotenv

import torch
import torchaudio
from transformers import AutoProcessor, AutoModelForCTC

from celery import Celery
from celery.result import AsyncResult
# from fastapi import FastAPI, UploadFile, File