from gemini_service import ask_gemini

question = "What is Saveetha Engineering College?"

print("\nConnecting to Gemini...")
answer = ask_gemini(question)

print("\nGEMINI ANSWER")
print("-" * 50)
print(answer)