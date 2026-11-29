"""Exact stage call allowlists; no execution or native imports."""
from research.abi_042 import definitions as abi
STAGES=('ffi','library','vocabulary','response')
ALLOWED={
 'ffi':[],
 'library':['ggml_backend_reg_count','ggml_backend_reg_get','ggml_backend_reg_name','ggml_backend_dev_count','ggml_backend_dev_get','ggml_backend_dev_type',
            'llama_model_default_params','llama_context_default_params','llama_sampler_chain_default_params','llama_backend_init','llama_backend_free'],
 'vocabulary':['ggml_backend_reg_count','ggml_backend_reg_get','ggml_backend_reg_name','ggml_backend_dev_count','ggml_backend_dev_get','ggml_backend_dev_type',
              'llama_backend_init','llama_backend_free','llama_model_default_params','llama_model_load_from_file','llama_model_free','llama_model_get_vocab','llama_vocab_n_tokens','llama_tokenize'],
 'response':sorted(set(abi.SIGNATURES)-{'llama_batch_init','llama_batch_free','llama_sampler_accept'})}

