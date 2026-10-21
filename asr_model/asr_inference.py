from library.packages import *
logger= logging.getLogger(__name__)


class ASRModel:
    def __init__(self, model_path: str):
        self.device= torch.device("cuda") if torch.cuda.is_available() else "cpu"
        if torch.cuda.is_available():
            logger.info(f"CUDA is available: {torch.cuda.get_device_name(0)}", 
                        extra= {"service": "asr_model"})
        else:
            logger.info("CUDA is not available. Using CPU.", 
                        extra= {"service": "asr_model"})

        logger.info(f"Loading model from {model_path}...", 
                    extra= {"service": "asr_model"})
        self.processor= AutoProcessor.from_pretrained(model_path)
        self.model= AutoModelForCTC.from_pretrained(model_path)
        self.model.to(self.device).eval()
        self.target_sr= self.processor.feature_extractor.sampling_rate
        logger.info(f"Model loaded successfully on {self.device}!", 
                    extra= {"service": "asr_model"})


    def transcribe(self, audio_path: str) -> str:
        waveform, sample_rate= torchaudio.load(audio_path)
        if sample_rate != self.target_sr:
            resampler= torchaudio.transforms.Resample(orig_freq= sample_rate, new_freq= self.target_sr)
            waveform= resampler(waveform)
            
        if waveform.shape[0] > 1:
            waveform= torch.mean(waveform, dim= 0, keepdim= True)
        
        waveform= waveform.squeeze()
        inputs= self.processor(waveform, sampling_rate= self.target_sr, return_tensors= "pt")
        inputs= {key: value.to(self.device) for key, value in inputs.items()}

        with torch.no_grad():
            logits= self.model(**inputs).logits

        predicted_ids= torch.argmax(logits, dim=-1)
        transcription= self.processor.batch_decode(predicted_ids)[0]
        
        return transcription