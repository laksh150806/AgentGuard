"""Local inference configuration shared by the support and benchmark commands."""

from agentguard import ollama


def add_model_options(parser, *, timeout=60, context_tokens=4096, max_tokens=512):
    parser.add_argument("--model", required=True, help="Installed local Ollama model")
    parser.add_argument("--model-digest", help="Require this installed manifest SHA-256 at preflight")
    parser.add_argument("--port", type=int, default=11434, help="Ollama port on 127.0.0.1")
    parser.add_argument("--timeout", type=int, default=timeout)
    parser.add_argument("--context-tokens", type=int, default=context_tokens)
    parser.add_argument("--max-tokens", type=int, default=max_tokens)
    parser.add_argument("--num-threads", type=int)


def local_client(args):
    return ollama.OllamaClient(args.model, port=args.port, timeout=args.timeout,
                               max_tokens=args.max_tokens, context_tokens=args.context_tokens,
                               num_threads=args.num_threads, expected_digest=args.model_digest)
