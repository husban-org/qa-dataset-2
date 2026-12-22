# qa-dataset-2 progress log (updated)

## Completed Batches (0268-0282)
- **Batch 0268**: 10 records (1 dropped, 9 kept) - Validated successfully (EXIT 0)
- **Batch 0278**: 10 records (1 dropped, 9 kept) - Validated successfully (EXIT 0)
- **Batch 0279**: 10 records (1 dropped, 9 kept) - Validated successfully (EXIT 0)
- **Batch 0280**: 10 records (1 dropped, 9 kept) - Validated successfully (EXIT 0)
- **Batch 0281**: 10 records (1 dropped, 9 kept) - Validated successfully (EXIT 0)
- **Batch 0281**: 10 records (1 dropped, 9 kept) - Validated successfully (EXIT 0)
- **Batch 0281**: 10 records (1 dropped, 9 kept) - Validated successfully (EXIT 0)
- **Batch 0282**: 10 records (2 dropped, 8 kept) - Validated successfully (EXIT 0)

## Current Status (final)
- **সব batch সম্পূর্ণ: queue-এর ০০১–৩৬১-এর প্রত্যেকটির জন্য `records2/batch_XXXX.jsonl` তৈরি।** ৩৬১টি ফাইলে ৩৬১০টি record।
- Full validation: `checked 3610 records, 0 with problems, 33 dropped` — EXIT 0।
- বাকি ছিল এমন batch (0283–0294, 0296–0349 ইত্যাদি) multiple agents দিয়ে সমাধান হয়েছে; কোনো unassigned batch নেই।

## Notes
- All records validated with 0 problems and valid refs/verse_list
- No Latin/Arabic/Devanagari characters found in authored fields (danda `।` ছাড়া)
- Only the permitted files created/overwritten per batch (no other repo files touched)
- ৩৩টি record `status: dropped` কারণসহ (হাদিস/ফিকহ-নির্ভর প্রশ্ন যেখানে কুরআনে সরাসরি বিধান নেই)
- ঝুঁকি: validator শুধু ফরম্যাট/ref যাচাই করে; আয়াত-বাছাই ও ব্যাখ্যার বিষয়বস্তু-যাচাই এখনো মানুষের পর্যালোচনার অপেক্ষায়
## ২২ ডিসেম্বর ২০২৬ — নতুন phase: qnadataset_v1 + v3 পুনর্লিখন
- STYLE.md v3: কুরআন-only পরিভাষা (হাদিস/ফিকহ/মাসআলা/মুফতি/আলেম/ইমাম ইত্যাদি নিষিদ্ধ), ফারসি শব্দের বদলে আরবি (সালাত, সিয়াম, উযূ, দুআ, নফল), "কুরআনে বিস্তারিত নেই" হলে নমনীয়তার ব্যাখ্যা + "আল্লাহ ভালো জানেন।", conversational কণ্ঠ।
- regen-এর ৩৬১ batch যান্ত্রিকভাবে পরিশোধিত (`regen/normalize_quran_only.py`), তারপর conversational পুনর্লিখন agent-দের দিয়ে wave-এ চলছে (0283–0361 সম্পন্ন/চলমান; 0001–0282 চলমান)।
- qnadataset_v1 Q&A: `/home/shaan/Projects/quran-data/datasets/alkawsar-qna/`-এর ৫২৪৬টি (২০০৭–২০২৬) record → dedupe করে ৫২১০; regen-এর সাথে মিলিয়ে ৮৮১৮ অনন্য। `alkawsar/queue/`-এ ৫২১টি batch; `alkawsar/records/`-এ format-2 রূপান্তর চলছে (শিরক-নিয়মসহ)। টোটাল শেষে regen + alkawsar merged dataset → GitHub push।

## চূড়ান্ত ফল (২২ ডিসেম্বর ২০২৬)
- regen: ৩৬১/৩৬১ batch সম্পূর্ণ, v3 conversational পুনর্লিখিত, validator EXIT 0।
- qnadataset_v1: ৫২১/৫২১ batch সম্পূর্ণ (৫২১০টি record, ৮টি dropped), সব EXIT 0; ২০০৭–২০২৬।
- চূড়ান্ত merged dataset: `alkawsar/final/combined_dataset.jsonl` ও `.json` — **৮৮০৭টি অনন্য record**, `validate.py`: `checked 8807 records, 0 with problems, 31 dropped` → EXIT 0।
