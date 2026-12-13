# Гүйцэтгэлийн тайлан

## Хэмжсэн өөрчлөлт

Guild message prefix шалгалтын өмнөх урсгалд guild бүрийн message тутамд нэг
`guild_settings` DB уншилт байсан. Шинэ repository cache нь guild тутамд 30
секундэд нэг удаагийн cold/expired уншилт, дээд тал нь 4096 cache entry-тэй.
Unit regression нь нэг TTL дотор хоёр prefix уншилтад нэг DB query, cache
update, expiry болон LRU eviction-ийг тоолдог. `set_prefix` DB write амжилттай
болсны дараа утгаа cache-д шинэчилдэг.

Энэ нь query count-ын хэмжилт; latency-ийн wall-clock benchmark биш.
Профайлын хүснэгт:

| Үзүүлэлт | Суурь | Энэ branch | Статус |
|---|---:|---:|---|
| Prefix DB query | Message бүрд 1 | Cache miss/expiry үед 1 | Тестээр тоолсон |
| Cache TTL | — | 30 сек | Хэрэгжүүлсэн |
| Cache дээд хэмжээ | — | 4096 guild | Хэрэгжүүлсэн |
| Command latency p50/p95 | Хэмжээгүй | Хэмжээгүй | Хүлээгдэж байна |
| RAM ба concurrent session | Хэмжээгүй | Хэмжээгүй | Хүлээгдэж байна |
| Media asset footprint | 541 файл, 415 MiB орчим | Өөрчлөлтгүй | Compression benchmark хийгдээгүй |
| Startup/deployment size | Хэмжээгүй | Хэмжээгүй | Хүлээгдэж байна |

`10x` бүхэл тоглоомын сайжралт гэж дүгнэх хэмжилт одоогоор алга. Дараагийн
performance шатанд representative command benchmark, p50/p95, RSS, active
session тоо, Docker image хэмжээ болон media attachment хэмжээг baseline-тай
харьцуулна.
