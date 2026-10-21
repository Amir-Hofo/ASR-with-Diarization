import os
import re
import sys
import ast
import json
import time
import string
import logging
from dotenv import load_dotenv

import torch
import torchaudio
from transformers import AutoProcessor, AutoModelForCTC