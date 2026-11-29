import os
import re
import sys
import ast
import json
import time
import uuid
import string
import shutil
import logging
import requests
from pathlib import Path
from dotenv import load_dotenv

import torch
import torchaudio
from transformers import AutoProcessor, AutoModelForCTC

from celery import Celery
from celery.result import AsyncResult

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient

from types import SimpleNamespace
from unittest.mock import Mock
import pytest