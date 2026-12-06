# Environment variables (put them in the .env file; never share it)
| Name | Required | Default | Meaning |
|---|---|---|---|
| SECRET_KEY | YES | none | 32+ random characters, signs login tokens. Server will not start without it |
| DATABASE_URL | no | sqlite:///./study.db | Use postgresql://... in production |
| ANTHROPIC_API_KEY | no | empty | Turns on real AI quizzes. Empty = free rule-based generator |
| AI_MODEL | no | claude-haiku-5-5 | AI model name |
| MAX_AI_QUIZZES_PER_DAY | no | 5 | AI quizzes per student per day |
| APP_TIMEZONE | no | Asia/Kolkata | Decides when a "day" starts |
| MAX_UPLOAD_MB | no | 10 | PDF size limit |
| MAX_PDF_PAGES | no | 300 | PDF page limit |
| MAX_DOCS_PER_USER | no | 30 | PDFs one student can keep |
| RL_LOGIN, RL_REGISTER, RL_UPLOAD, RL_GENERATE | no | 10/300, 5/3600, 10/3600, 10/3600 | Rate limits as `calls/seconds` |
| LOG_LEVEL | no | INFO | Logging detail |
