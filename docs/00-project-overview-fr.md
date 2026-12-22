# TiersCheck — Présentation du Projet

**Version :** 1.2 · **Date :** 22 décembre 2026

## 1. Synthèse exécutive

**TiersCheck** est une plateforme de préparation, de fiabilisation des référentiels clients et d'audit de conformité pré-émission conçue pour accompagner la réforme française de la facturation électronique (2026–2027).

Avant qu'une entreprise puisse émettre ses factures électroniques via une plateforme agréée, deux prérequis opérationnels doivent être réunis : son **référentiel clients** (raison sociale, SIREN/SIRET, numéro de TVA, adresse) doit être exact, et ses **modèles de factures** doivent comporter l'ensemble des mentions légales obligatoires. Sur le terrain, la majorité des TPE/PME disposent d'exports tableur dégradés et de modèles Word ou Excel incomplets.

TiersCheck intervient en amont de l'échéance légale. L'outil permet aux dirigeants et aux cabinets d'expertise comptable de nettoyer et vérifier leurs fichiers clients auprès des référentiels publics officiels, de préparer le contrôle d'adressage dans l'Annuaire national, et d'auditer leurs modèles de factures au regard des exigences 2027—afin d'éviter les rejets de factures et les sanctions fiscales dès le passage en production.

---

## 2. Contexte réglementaire et enjeux marché

### Calendrier d'application de la réforme
- **1er septembre 2026 (déjà en vigueur) :** Obligation de **réception** des factures électroniques pour toutes les entreprises assujetties à la TVA en France, et obligation d'**émission** et de *e-reporting* pour les Grandes Entreprises (GE) et ETI.
- **1er septembre 2027 (échéance cible) :** Obligation d'**émission** et de *e-reporting* pour les PME, TPE et micro-entreprises.

### Risques opérationnels et financiers
1. **Sanctions fiscales directes :** En application de la Loi de finances pour 2026, l'émission d'une facture hors circuit électronique obligatoire expose l'entreprise à une **amende de 50 € par facture**, plafonnée à **15 000 € par année civile**.
2. **Rejets de factures et tensions de trésorerie :** Toute facture comportant un identifiant client erroné, un établissement fermé ou une mention légale manquante est rejetée par la plateforme du destinataire, retardant l'encaissement.
3. **Référentiels clients dégradés :** Les exports CRM et tableurs courants génèrent des corruptions silencieuses : SIREN/SIRET manquants, entreprises radiées, zéros initiaux supprimés, ou conversion en notation scientifique Excel (ex. `7,32829E+13`).
4. **Modèles de factures non conformes :** Les factures éditées sous Word, Excel ou logiciels anciens omettent fréquemment les **quatre nouvelles mentions obligatoires** applicables en 2027, ainsi que certaines mentions B2B historiques.

---

## 3. Positionnement produit et périmètre

> [!IMPORTANT]
> **Limite de périmètre :** TiersCheck est une **Solution Compatible** dédiée à la préparation et à l'audit pré-émission. Ce n'est **pas** une *Plateforme Agréée (PA)* : le produit ne transmet aucune facture à la DGFiP, au PPF ou à une PA tierce, et ne réalise aucun *e-reporting*.

| Critère | TiersCheck (v1) | Plateforme Agréée (PA) | Portail Public de Facturation (PPF) |
| :--- | :--- | :--- | :--- |
| **Statut réglementaire** | *Solution Compatible* (pré-émission) | Plateforme immatriculée par la DGFiP | Infrastructure publique de l'État |
| **Rôle principal** | Nettoyage clients, audit PDF, génération/validation Factur-X | Émission, réception, contrôle fiscal, routage des statuts | Annuaire central d'adressage et concentrateur fiscal |
| **Transmission de factures** | **Non** (export local uniquement) | **Oui** (routage inter-PA et PPF) | **Non** (annuaire et concentrateur fiscal) |
| **Fenêtre d'usage** | Préparation (T-90 jours à T0) et contrôles ponctuels | Exploitation quotidienne continue | Exploitation continue |

---

## 4. Fonctionnalités clés

1. **Assainissement des référentiels clients :**
   Importe les fichiers clients CSV et Excel, répare automatiquement les corruptions tableur (notation scientifique, zéros initiaux perdus, caractères parasites), valide les identifiants français (SIREN/SIRET) et clés TVA, vérifie le statut d'activité auprès des données publiques officielles, signale les établissements fermés, calcule hors ligne les numéros de TVA manquants et retrouve les identifiants absents par rapprochement raison sociale / code postal.
2. **Passerelle Annuaire PPF (Chorus Pro) :**
   Exporte les SIREN à 9 chiffres validés et dédupliqués en lots `.txt` conformes aux limites de Chorus Pro pour dépôt sur l'Annuaire national, puis réimporte et consolide les résultats d'adressage dans le fichier client d'origine.
3. **Exports préréglés pour logiciels comptables (hors PA) :**
   Met en forme localement les fichiers clients nettoyés aux formats d'import CSV/XLSX préréglés pour **Pennylane**, **Tiime** et **Sage / Cegid** (zéros initiaux préservés au format texte et neutralisation des formules tableur) — simple mise en forme locale, sans aucune connexion ni transmission à une *Plateforme Agréée*.
4. **Audit de conformité des modèles de factures :**
   Analyse tout spécimen de facture PDF (natif ou scanné) et le contrôle au regard des **quatre nouvelles mentions obligatoires 2027** et des règles B2B françaises en vigueur, avec une restitution claire (**Vert / Ambre / Rouge**) et des recommandations actionnables en français.
5. **Génération et validation Factur-X :**
   Génère une facture de test conforme au format Factur-X 1.10 ou contrôle un fichier Factur-X existant en traduisant chaque anomalie technique en français clair.

---

## 5. Utilisateurs cibles et modèle d'usage

> [!IMPORTANT]
> **Positionnement commercial *cabinet-first* :** les **cabinets d'expertise comptable** (**Pack Cabinet — 299 € HT**) constituent la **cible commerciale principale** de TiersCheck. Le palier **Gratuit TPE** (`<= 100` clients) sert d'entonnoir d'acquisition et le **Pass PME (49 € HT)** répond aux besoins des PME en libre-service. La tarification est toujours forfaitaire — jamais facturée à la ligne et sans abonnement récurrent.

### Cabinets d'Expertise Comptable — Cible commerciale principale
*Gestionnaires de 50 à 500 dossiers TPE/PME avant l'échéance de septembre 2027.*
- **Pack Cabinet :** Souscription unique (**299 € HT**, valable jusqu'au 31 octobre 2027) donnant accès à des dossiers clients isolés.
- **Industrialisation :** Traitement en lot des fichiers clients dégradés, préparation des lots Annuaire Chorus Pro, exports préréglés (`Pennylane`, `Tiime`, `Sage / Cegid`) et audit des modèles de factures sur l'ensemble du portefeuille.
- **Rapports en marque blanche :** Export de rapports d'audit PDF personnalisés au logo et aux coordonnées du cabinet pour remise directe aux dirigeants.

### Dirigeants et DAF de TPE / PME — Entonnoir d'acquisition & libre-service
*Entreprises de 1 à 50 salariés facturant sous Word, Excel ou logiciel ancien.*
- **Accès sans friction :** Import d'un fichier clients ou d'un spécimen PDF sans création de compte préalable, ou test immédiat sans aucune exposition de données réelles grâce au fichier exemple intégré, à l'aperçu interactif et à l'exemple d'audit PDF.
- **Gratuit TPE (jusqu'à 100 clients) :** Nettoyage complet, enrichissement SIRENE, export CSV/Excel, préréglages locaux et lots Annuaire Chorus Pro gratuits jusqu'à **100 clients**, plus **1 audit PDF complet** et les outils Factur-X 1.10 — sans compte.
- **Pass PME (49 € HT, paiement unique jusqu'au 31/10/2027) :** **Fichiers clients illimités** (jusqu'à 25 Mo / 50 000 lignes, ré-imports inclus), exports Annuaire PPF illimités et **10 audits de factures PDF** pour une entreprise (sans abonnement).

---

## 6. Engagements de confidentialité et souveraineté

- **Hébergement européen :** L'ensemble de l'infrastructure applicative, du stockage temporaire et des traitements d'IA est localisé exclusivement dans l'Union Européenne (France).
- **Purge automatique à 24 heures & suppression en 1 clic :** Tous les fichiers clients et factures PDF importés sont automatiquement et définitivement supprimés sous **24 heures**, avec possibilité de **suppression immédiate en 1 clic** par l'utilisateur.
- **Aucun entraînement d'IA :** Les données clients ne sont jamais utilisées pour entraîner des modèles d'intelligence artificielle.

---

## 7. Feuille de route

- **Décembre 2026 – Mai 2027 :** Phase de R&D et de validation sur jeux de données synthétiques.
- **Juin 2027 (T-90 jours) :** Lancement commercial, 90 jours avant l'obligation d'émission du 1er septembre 2027 pour les TPE/PME.
