# Second Brain — istruzioni per Claude

## Knowledge base (obbligatorio)

Quando risolvi un problema non banale (errore di ambiente, bug con causa non ovvia, documentazione
stantia, diagnosi che ha richiesto più tentativi), prima di chiudere il lavoro:

1. scrivi `docs/knowledge-base/<slug>.md` con le sezioni: Sintomo, Causa radice, Come l'abbiamo
   confermata, Risoluzione, Lezione per il futuro, Riferimenti (modello: i casi già presenti);
2. aggiungi una riga alla tabella di `docs/knowledge-base/README.md`;
3. includilo nel commit del lavoro.

## Messaggi di commit

Diventano voci del diario nel vault Obsidian: oggetto in italiano all'imperativo, corpo che spiega
il **perché** della modifica, non solo il cosa.

## Sincronizzazione col vault Obsidian

L'hook `scripts/git-hooks/post-commit` lancia `scripts/obsidian_sync.py` a ogni commit (diario,
copia della KB, tabella delle feature `specs/`). Su un clone nuovo va attivato una volta con
`git config core.hooksPath scripts/git-hooks`. Non modificare a mano le note generate nel vault.
