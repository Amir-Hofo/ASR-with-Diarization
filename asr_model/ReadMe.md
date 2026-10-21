# Base Model Reference
The model utilized in this project is fine-tuned on top of the [Facebook W2v-BERT 2.0](https://huggingface.co/facebook/w2v-bert-2.0) architecture. 

# Expected Directory Structure & Contents

Once downloaded, your directory should contain the following files:

| File Name | Size | Purpose & Description |
| :--- | :--- | :--- |
| `model.safetensors` | 2.3 GB | The actual fine-tuned model weights, saved in the secure and fast-loading Safetensors format. |
| `config.json` | 1.9 KB | The architectural configuration file required to initialize the `AutoModelForCTC` class. |
| `vocab.json` | 489 B | The vocabulary mapping used by the CTC head to decode predicted tensor IDs back into readable text. |
| `preprocessor_config.json` | 275 B | Configuration parameters (like target sampling rate) required by the `AutoProcessor` to handle raw audio inputs. |