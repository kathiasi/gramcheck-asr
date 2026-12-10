input_path = "sme_Comparison_4_models.txt"
output_path = "sme_Comparison_4_models_vertical.txt"

with open(input_path, encoding="utf-8") as f:
    lines = f.readlines()

header = lines[0].strip().split("\t")
# header: filename, Parakeet, filename, Whisper_Old, filename, wav2vec2, filename, Whisper_New
model_names = [header[1], header[3], header[5], header[7]]

with open(output_path, "w", encoding="utf-8") as out:
    for line in lines[1:]:
        cols = line.strip().split("\t")
        if len(cols) < 8:
            continue
        filename = cols[0]
        transcriptions = [cols[1], cols[3], cols[5], cols[7]]
        out.write(f"FILE: {filename}\n")
        for model, text in zip(model_names, transcriptions):
            out.write(f"  {model}:\t{text}\n")
        out.write("\n")

print("Done. Written to", output_path)
