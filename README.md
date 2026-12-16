# stop-spam

A small Python script that makes one-page opt-out letters to junk mail senders, plus made-up sample data to try it with.

It is part of Stop Spam and Junk Mail: https://helpful.systems/stop-spam/

## What the script does

`make_letters.py` reads a JSON file of senders and writes:

- one PDF per letter, each exactly one page
- one merged PDF with every letter, one letter per page
- a price estimate for mailing them

The recipient's address sits in the same spot on every page, where window envelopes and print-and-mail services such as LetterStream look for it. That way one merged PDF can be split into one letter per page.

There are four kinds of letter: `house` (stop marketing to this address), `credit` (also asks to stop prescreened credit offers), `org` (stop solicitations, keep essential membership notices) and `former` (this person no longer lives here).

## Run it

```
python3 -m pip install "reportlab>=4,<6" "pypdf>=4,<7"
python3 make_letters.py letters.example.json "Opt-out letters"
```

Use a new, empty output folder each run. Copy `letters.example.json`, put in your own household and senders, and run it on your copy.

The script only makes PDFs. It sends nothing and contacts no one.

## Using an AI

The Claude plugin builds the letters itself and doesn't need this script. For other AIs, the guide on the website explains the whole process and uses this script.

## License

MIT
