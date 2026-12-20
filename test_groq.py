from groq_service import ask_groq


question = "Compare CNNs and Vision Transformers for medical image classification."


print("Starting Groq test...")


answer = ask_groq(question)


print("\nGROQ AI ANSWER")
print("-" * 50)

print(answer)