from openrouter_service import ask_openrouter

question = "Compare CNNs and Vision Transformers for medical image classification."

print("Starting OpenRouter test...")

answer = ask_openrouter(question)

print("\nOPENROUTER AI ANSWER")
print("-" * 50)

print(answer)