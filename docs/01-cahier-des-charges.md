# Cahier des Charges — TiersCheck

**Préparation, assainissement des référentiels clients et audit de conformité pré-émission pour la réforme française de la facturation électronique (2026–2027)**

---

## 1. Métadonnées & Historique des versions

| Attribut | Valeur |
| :--- | :--- |
| **Nom de travail du produit** | **TiersCheck** (dépôt : `facture-preflight`) |
| **Version du document** | 1.2 |
| **Date** | 22 décembre 2026 |
| **Statut** | *Référentiel v0.3.0 — Modules M1–M5, exports préréglés & durcissement implémentés* |
| **Auteur** | Zain |
| **Périmètre** | *Solution Compatible* de préparation, nettoyage et audit pré-émission (v1) |
| **Calendrier** | R&D personnelle (décembre 2026 – mai 2027, 0 € de revenu) ; Lancement commercial : **juin 2027** (T-90 jours) |

### Historique des versions

| Version | Date | Auteur | Modifications |
| :--- | :--- | :--- | :--- |
| 1.0 | 19/12/2026 | Zain | Rédaction initiale complète du Cahier des Charges TiersCheck et du référentiel `SYS-*`. |
| 1.1 | 19/12/2026 | Zain | Alignement tarifaire (49 € HT / 299 € HT), ajout de la purge immédiate en 1 clic et des modes démo sans exposition de données. |
| 1.2 | 22/12/2026 | Zain | Positionnement *cabinet-first* (Pack Cabinet cible commerciale principale ; Gratuit TPE = entonnoir d'acquisition ; Pass PME = palier SME en libre-service), prix fixe jamais facturé à la ligne, ajout des exports préréglés Pennylane / Tiime / Sage-Cegid (`SYS-FUNC-015`). |

---

## 2. Contexte Réglementaire, Tendances Marché & Enjeux (décembre 2026)

### 2.1 État des lieux réglementaire
La réforme française de la facturation électronique (*e-invoicing* B2B domestique et *e-reporting* des transactions internationales et B2C) est entrée dans sa phase d'application effective :
- **1er septembre 2026 (déjà en vigueur)** : Obligation de **réception** des factures électroniques pour l'ensemble des entreprises assujetties à la TVA en France, et obligation d'**émission** et de *e-reporting* pour les Grandes Entreprises (GE) et les Entreprises de Taille Intermédiaire (ETI).
- **1er septembre 2027 (échéance cible)** : Obligation d'**émission** et de *e-reporting* pour les Petites et Moyennes Entreprises (PME), les Très Petites Entreprises (TPE) et les micro-entreprises.

### 2.2 Risques financiers et opérationnels
En application de la Loi de finances pour 2026, l'émission d'une facture en dehors du circuit électronique obligatoire expose l'entreprise émettrice à une **amende de 50 € par facture**, plafonnée à **15 000 € par année civile**. À cela s'ajoutent l'amende de **500 € par transmission** manquante en *e-reporting* (plafonnée à **15 000 € par an**) ainsi que la sanction pour absence de PA de réception (**500 €** après mise en demeure de 3 mois, puis **1 000 € par trimestre** de retard). Au-delà de la sanction fiscale, toute facture comportant un identifiant tiers erroné ou une mention légale manquante est rejetée par la **Plateforme Agréée (PA)** du destinataire, retardant l'encaissement et fragilisant la trésorerie.

### 2.3 Points de friction constatés sur le terrain
Depuis la vague d'entrée en vigueur de septembre 2026, les TPE/PME et les *cabinets d'expertise comptable* se heurtent à quatre goulots d'étranglement majeurs :
1. **Référentiels clients corrompus** : Fichiers CRM et exports Excel contenant des numéros SIREN/SIRET absents, périmés (entreprises radiées), tronqués par suppression des zéros initiaux ou convertis en notation scientifique Excel (`7,32829E+13`).
2. **Incertitude sur l'adressage Annuaire PPF** : Difficulté pour les PME et cabinets à vérifier en masse quels clients disposent d'une adresse de réception déclarée dans l'Annuaire central du **Portail Public de Facturation (PPF)**.
3. **Modèles de factures historiques non conformes** : Factures émises sous Word, Excel ou logiciels anciens omettant les 4 nouvelles mentions obligatoires (Art. 242 nonies A du CGI / Décret 2022-1299) ou certaines mentions B2B historiques.
4. **Engorgement de l'onboarding des PA** : Les PA se concentrent sur le routage fiscal et le cycle de vie des factures, laissant aux entreprises et à leurs experts-comptables la charge de nettoyer leurs données et modèles avant la bascule.

---

## 3. Positionnement Produit & Limites de Périmètre

**TiersCheck** est une **Solution Compatible** (outil de préparation et d'audit en amont).

> [!IMPORTANT]
> **Limite de périmètre non négociable :** TiersCheck n'est **pas** une Plateforme Agréée (PA). Le produit ne transmet aucune facture à la DGFiP, au PPF ou à une PA tierce, ne réalise aucun *e-reporting*, et ne requiert ni immatriculation DGFiP, ni certification ISO 27001 ou SecNumCloud.

### 3.1 Tableau comparatif (In-Scope / Out-of-Scope)

| Critère | TiersCheck (v1) | Plateforme Agréée (PA) | Portail Public de Facturation (PPF) |
| :--- | :--- | :--- | :--- |
| **Statut réglementaire** | *Solution Compatible* (pré-émission) | Immatriculée par la DGFiP (3 ans renouvelables) | Infrastructure publique de l'État |
| **Rôle principal** | Nettoyage SIREN/SIRET, audit PDF, génération/validation Factur-X | Émission, réception, contrôle fiscal, transmission des statuts | **Annuaire** central d'adressage et concentrateur de données fiscales |
| **Transmission de factures** | **Non** (export local uniquement) | **Oui** (routage inter-PA et PPF) | **Non** (depuis octobre 2024) |
| **E-reporting TVA** | **Non** | **Oui** | **Réception** des flux agrégés |
| **Cible temporelle** | Préparation T-90 jours à T0 (et contrôle ponctuel) | Exploitation continue post-raccordement | Exploitation continue |

### 3.2 Hors périmètre (v1)
Sont explicitement exclus de la version 1 :
- L'immatriculation en tant que Plateforme Agréée (PA) et la connexion API directe aux PA (norme AFNOR XP Z12-013).
- La transmission de factures électroniques et la gestion des statuts de cycle de vie (*déposée, rejetée, refusée, encaissée*).
- Le *e-reporting* des transactions B2C ou internationales.
- La synchronisation bidirectionnelle en temps réel avec des ERP ou logiciels comptables.

---

## 4. Cibles Utilisateurs, Personas & Parcours Clés

> [!IMPORTANT]
> **Hiérarchie commerciale (v1.2) :** la cible commerciale **principale** est la **Persona B — cabinets d'expertise comptable** (**Pack Cabinet 299 € HT**, 50 à 500 clients, réparation de fichiers Excel sales en lot, exports prêts pour l'import PA/logiciel, rapports PDF en marque blanche). La **Persona A** est servie par le palier **Gratuit TPE (≤ 100 clients)**, entonnoir d'acquisition et de bouche-à-oreille, et par le **Pass PME (49 € HT)**, palier SME en libre-service à prix fixe. Aucune facturation à la ligne ni abonnement récurrent.

### Persona A (secondaire — entonnoir) : Dirigeant ou Responsable Administratif et Financier (TPE / PME)
- **Profil** : Entreprise de 1 à 50 salariés facturant sous Word, Excel ou un logiciel non encore raccordé à une PA. Souhaite être prête avant le 1er septembre 2027 sans projet informatique complexe.
- **Parcours clé (« Cheval de Troie » en libre-service)** :
  1. Importe son fichier clients (CSV/Excel) ou un spécimen de facture PDF sans création de compte.
  2. Bénéficie gratuitement du nettoyage complet et de l'export (CSV/Excel & Chorus Pro) jusqu'à **100 clients**, ou réalise **1 audit PDF gratuit**.
  3. Au-delà de 100 clients, active le **Pass PME (49 € HT, paiement unique valable jusqu'au 31 octobre 2027)** pour des **fichiers clients illimités** et **10 audits de factures PDF** (ou le Pack Cabinet pour des audits illimités en marque blanche).

### Persona B (principale — cible commerciale) : Collaborateur ou Associé en Cabinet d'Expertise Comptable
- **Profil** : Cabinet gérant 50 à 500 dossiers TPE/PME. Cherche un outil industrialisé pour auditer et assainir les portefeuilles clients avant l'été 2027, tout en valorisant son accompagnement.
- **Parcours clé (Espace Cabinet multi-dossiers)** :
  1. Souscrit un **Cabinet Pack** (299 € HT, valable jusqu'au 31 octobre 2027) et crée un espace isolé par dossier client.
  2. Exécute le nettoyage SIREN/SIRET en lot, génère les fichiers `.txt` pour l'Annuaire Chorus Pro, et réimporte les résultats d'adressage.
  3. Audite les modèles de factures des clients et exporte un **rapport d'audit PDF en marque blanche** (logo et coordonnées du cabinet) à remettre au dirigeant.
  4. Télécharge le fichier nettoyé au **format d'import du logiciel du client** (Pennylane, Tiime, Sage/Cegid) — simple mise en forme locale, sans connexion ni transmission à une PA.

---

## 5. Exigences Système (*System Requirements*)

### 5.1 Exigences Fonctionnelles (`SYS-FUNC-*`)

| ID | Priorité | Persona | Exigence | Valeur client / Justification |
| :--- | :--- | :--- | :--- | :--- |
| `SYS-FUNC-001` | `MUST` | A, B | **M1 — Import & détection CSV/Excel :** Le système doit accepter l'import de fichiers clients (`.csv`, `.xlsx`, `.xls`) et détecter automatiquement l'encodage, le séparateur et les colonnes d'identification (SIREN, SIRET, TVA, raison sociale, adresse). | Élimine les manipulations manuelles préalables sous Excel. |
| `SYS-FUNC-002` | `MUST` | A, B | **M1 — Réparation des corruptions Excel :** Le système doit corriger automatiquement la notation scientifique Excel (ex. `7,32829E+13`), restaurer les zéros initiaux supprimés et nettoyer les espaces ou caractères parasites dans les identifiants. | Récupère les identifiants corrompus par les exports tableur courants. |
| `SYS-FUNC-003` | `MUST` | A, B | **M1 — Validation mathématique & calcul TVA :** Le système doit vérifier chaque SIREN (9 chiffres) et SIRET (14 chiffres) selon l'algorithme de Luhn et la règle modulo-5 spécifique à La Poste (`356000000`), contrôler la clé des numéros de TVA intracommunautaire français, et calculer automatiquement hors ligne le numéro de TVA intracommunautaire français pour tout SIREN actif validé qui en est dépourvu. | Détecte instantanément les erreurs de saisie avant tout appel externe et complète les fiches clients. |
| `SYS-FUNC-004` | `MUST` | A, B | **M1 — Enrichissement & statut d'activité :** Le système doit interroger le référentiel public officiel des entreprises pour enrichir la raison sociale, l'adresse et le code NAF, et signaler explicitement les établissements fermés ou cessés. | Évite d'émettre des factures vers des entités radiées. |
| `SYS-FUNC-005` | `MUST` | A, B | **M1 — Rapprochement flou (*fuzzy matching*) :** Lorsqu'un SIREN/SIRET est absent ou invalide mais que la raison sociale et le code postal sont présents, le système doit proposer une correspondance probable avec un indice de confiance. | Permet de retrouver des identifiants manquants dans les CRM incomplets. |
| `SYS-FUNC-006` | `MUST` | A, B | **M2 — Export Annuaire PPF (Chorus Pro) :** Le système doit exporter les SIREN à 9 chiffres validés et dédupliqués sous forme de fichiers `.txt` respectant **simultanément `<= 5 000` SIREN par fichier et une taille strictement inférieure à 1 Mo par lot** pour dépôt manuel sur `facturation.chorus-pro.gouv.fr`. | Contourne l'absence d'accès API Annuaire pour les non-PA. |
| `SYS-FUNC-007` | `MUST` | A, B | **M2 — Réimport & rapprochement Annuaire :** Le système doit permettre le réimport du fichier de résultat téléchargé depuis Chorus Pro et joindre l'état d'adressage PA à chaque ligne du fichier clients d'origine. | Automatise la consolidation de l'état d'adressage des clients. |
| `SYS-FUNC-008` | `MUST` | A, B | **M3 — Extraction de spécimen PDF :** Le système doit analyser un spécimen de facture PDF (natif ou scanné) et en extraire les champs structurés (émetteur, acheteur, montants, dates, mentions légales). | Permet d'auditer n'importe quel modèle de facture existant. |
| `SYS-FUNC-009` | `MUST` | A, B | **M3 — Restitution visuelle & recommandations :** Le système doit restituer un score de conformité par critère (Vert / Ambre / Rouge) accompagné d'explications et de recommandations actionnables en français clair. | Rend le diagnostic immédiatement compréhensible par un non-juriste. |
| `SYS-FUNC-010` | `SHOULD` | A, B | **M4 — Génération Factur-X 1.10 :** Le système doit générer une facture de test conforme au format **Factur-X 1.10** (PDF/A-3 intégrant un XML UN/CEFACT CII au profil `EN 16931`) à partir de données structurées. | Fournit un exemple concret et exploitable de facture électronique conforme. |
| `SYS-FUNC-011` | `SHOULD` | A, B | **M4 — Validation Factur-X & traduction française :** Le système doit valider un fichier Factur-X existant (conteneur, schéma XSD et règles métier françaises) et traduire chaque erreur technique en français clair. | Permet aux utilisateurs de vérifier leurs propres exports sans lire de XML. |
| `SYS-FUNC-012` | `MUST` | A | **M5 — Gratuit TPE sans compte & démo sans exposition :** Le système doit offrir le nettoyage complet et l'export (CSV/Excel & Chorus Pro) gratuitement sans création de compte jusqu'à **100 clients** par fichier (au-delà, aperçu des 100 premières lignes enrichies), **1 audit de spécimen PDF**, ainsi que des parcours de démonstration sur données fictives (fichier exemple et exemple d'audit PDF). | Réduit la friction d'acquisition (« Cheval de Troie ») pour les TPE/commerces locaux et rassure avant tout import réel. |
| `SYS-FUNC-013` | `MUST` | A | **M5 — Pass PME (paiement unique espace entreprise) :** Le système doit proposer un **Pass PME** (**49 € HT**, paiement unique valable jusqu'au 31 octobre 2027 pour une entreprise) débloquant les fichiers clients illimités (ré-imports inclus), l'export Annuaire PPF illimité et **10 audits de factures PDF**. | Monétise la conformité 2027 des PME sans abonnement récurrent ni facturation punitive au fichier. |
| `SYS-FUNC-014` | `SHOULD` | B | **M5 — Espace Cabinet & Marque blanche :** Le système doit permettre aux cabinets titulaires d'un **Cabinet Pack** (**299 € HT**, valable jusqu'au 31 octobre 2027) de gérer des dossiers clients isolés et d'exporter des rapports d'audit PDF en marque blanche (logo et nom du cabinet). | Permet aux cabinets d'industrialiser et de valoriser leur mission de conseil. |
| `SYS-FUNC-015` | `SHOULD` | B, A | **M2 — Exports préréglés (hors PA) :** Le système doit proposer, en option sur l'export CSV/XLSX, des préréglages de colonnes `pennylane`, `tiime` et `sage_cegid` (plan tiers : séparateur `;`, SIREN/SIRET en texte, TVA intra, raison sociale, code postal, ville, statut PA), l'export `standard` restant le défaut. Mise en forme **locale uniquement** : aucune connexion ni transmission à une PA ou à un tiers. Les en-têtes Tiime/Sage/Cegid doivent être confrontés au modèle d'import officiel du logiciel avant usage. | Répond à « ma PA gère déjà la facturation » : nous nettoyons le fichier sale *avant* import, quel que soit l'outil du client, à prix fixe. |

### 5.2 Exigences Réglementaires & Conformité (`SYS-REG-*`)

| ID | Priorité | Persona | Exigence | Valeur client / Justification |
| :--- | :--- | :--- | :--- | :--- |
| `SYS-REG-001` | `MUST` | A, B | **4 nouvelles mentions obligatoires (1er sept. 2027) :** L'auditeur M3 doit contrôler : (1) le SIREN à 9 chiffres de l'acheteur, (2) l'adresse de livraison des biens si distincte de l'adresse de facturation, (3) la nature de l'opération (*livraison de biens*, *prestation de services*, *opérations mixtes*), et (4) la mention *« Option pour le paiement de la TVA d'après les débits »* (signalée en **Ambre** pour vérification si des services/mixtes sont détectés, jamais en Rouge par seule absence). | Reflète exactement le Décret 2022-1299 et évite les faux positifs bloquants. |
| `SYS-REG-002` | `MUST` | A, B | **Mentions B2B françaises historiques :** L'auditeur M3 doit vérifier la présence des mentions B2B obligatoires (Art. L441-9 C. com. et Art. 242 nonies A CGI) : identité et SIREN/SIRET/RCS du vendeur, numéro séquentiel et date d'émission, identité/adresse de l'acheteur, décomposition HT/TVA/TTC et taux, date d'échéance, taux des pénalités de retard et indemnité forfaitaire de 40 €. | Garantit que le modèle de facture est conforme au droit commun en vigueur. |
| `SYS-REG-003` | `MUST` | A, B | **Alignement normatif AFNOR & Factur-X :** Les contrôles et générations doivent s'aligner sur les normes **AFNOR XP Z12-012 v1.5** (publiée le 10 décembre 2026, profils `EN 16931` et `EXTENDED-CTC-FR`, règles `BR-FR-CTC`), **XP Z12-014 v1.5** (publiée le 10 décembre 2026) et **Factur-X 1.10 / ZUGFeRD 2.6** (publiée le 8 décembre 2026, en précisant que le profil `BASIC WL` n'est toléré en France que jusqu'au 1er septembre 2027). | Assure la compatibilité technique avec les contrôles des PA. |
| `SYS-REG-004` | `MUST` | A, B | **RGPD, purge automatique à 24 heures & suppression en 1 clic :** Tous les fichiers clients et factures PDF importés doivent être automatiquement et définitivement supprimés sous **24 heures** maximum (avec possibilité de suppression immédiate en 1 clic par l'utilisateur), sans aucun entraînement de modèles d'IA sur les données clients. | Minimise l'exposition RGPD et protège le secret des affaires. |
| `SYS-REG-005` | `MUST` | A, B | **Mention légale non-PA :** L'interface et les rapports PDF exportés doivent afficher explicitement que TiersCheck est une *Solution Compatible* de préparation et non une Plateforme Agréée (PA). | Prévient toute ambiguïté juridique vis-à-vis des utilisateurs. |

### 5.3 Exigences Non-Fonctionnelles (`SYS-NFR-*`)

| ID | Priorité | Persona | Exigence | Valeur client / Justification |
| :--- | :--- | :--- | :--- | :--- |
| `SYS-NFR-001` | `MUST` | A, B | **Interface et rapports 100 % en français :** L'ensemble de l'interface, des messages d'erreur et des rapports PDF doit être rédigé en français professionnel clair, sans jargon XML brut. | Condition indispensable d'adoption par les TPE/PME et cabinets. |
| `SYS-NFR-002` | `MUST` | A, B | **Réactivité perçue & résilience aux limites externes :** L'utilisateur doit visualiser l'avancement du traitement en temps réel ; le système doit absorber les limitations de débit de l'API publique (7 req/s par IP, 30 req/s par ASN) sans perte de données. | Évite l'abandon utilisateur sur les fichiers volumineux. |
| `SYS-NFR-003` | `MUST` | A, B | **Résidence des données en Union Européenne :** L'hébergement applicatif, le stockage des données et les traitements d'IA doivent être exclusivement localisés dans l'Union Européenne (France privilégiée). | Exigence de souveraineté et de conformité RGPD. |
| `SYS-NFR-004` | `MUST` | A, B | **Sobriété financière en phase R&D :** L'architecture doit fonctionner à coût fixe quasi nul (0 € à 15 €/mois) durant la phase R&D (décembre 2026 – mai 2027). | Contrainte budgétaire du porteur de projet avant lancement. |
| `SYS-NFR-005` | `SHOULD` | A, B | **Accessibilité :** L'interface web doit respecter les critères essentiels d'accessibilité WCAG 2.1 niveau AA / RGAA (contrastes, navigation clavier, libellés explicites). | Assure l'utilisabilité pour tous les profils d'utilisateurs. |

### 5.4 Exigences de Sécurité (`SYS-SEC-*`)

| ID | Priorité | Persona | Exigence | Valeur client / Justification |
| :--- | :--- | :--- | :--- | :--- |
| `SYS-SEC-001` | `MUST` | B | **Cloisonnement multi-tenant :** Les données, fichiers et rapports d'un espace cabinet ou d'une session anonyme ne doivent jamais être accessibles par un autre utilisateur ou cabinet. | Prévient toute fuite de données entre dossiers clients. |
| `SYS-SEC-002` | `MUST` | A, B | **Garantie de stockage éphémère :** Les fichiers importés et générés ne doivent jamais persister au-delà de la fenêtre de 24 heures, ni dans les journaux applicatifs. | Garantit l'effectivité de la purge RGPD. |
| `SYS-SEC-003` | `MUST` | A, B | **Protection des entreprises non-diffusibles :** Lorsqu'une entreprise est marquée non-diffusible (`statut_diffusion` = `N` ou `P`), le système doit préserver les données d'origine saisies par l'utilisateur et signaler le statut *« Non-diffusible »* sans écrasement. | Évite la perte de données clients protégées par le statut INSEE. |
| `SYS-SEC-004` | `MUST` | A, B | **Chiffrement en transit et au repos :** Toutes les communications doivent être chiffrées en transit (TLS 1.2+) et les fichiers stockés temporairement doivent être chiffrés au repos. | Protection standard des données financières et d'identité. |

---

## 6. Critères d'Acceptation Métier, Risques & Calendrier

### 6.1 Indicateurs de Succès (KPIs — Lancement juin–août 2027)
- **Taux de résolution SIREN/SIRET (M1)** : >= 90 % des lignes valides ou corrigibles enrichies sans intervention manuelle.
- **Précision d'extraction PDF (M3)** : >= 95 % de rappel sur les 4 nouvelles mentions CGI sur factures PDF natives.
- **Conversion Aperçu -> Payant (Persona A)** : >= 8 % des sessions ayant importé un fichier complet.
- **Adoption Cabinets (Persona B)** : >= 25 cabinets actifs sur le *Cabinet Pack* avant le 1er septembre 2027.
- **Conformité RGPD** : 100 % des fichiers éphémères purgés sous 24 heures.

### 6.2 Calendrier directeur & Risques
- **Décembre 2026 – Mai 2027 (R&D personnelle)** : Développement itératif, tests sur jeux de données anonymisés, coût fixe proche de 0 €, aucune activité commerciale publique ni facturation.
- **Juin 2027 (Lancement commercial à T-90 jours)** : Ouverture des paiements en ligne (offre TPE/PME + *Cabinet Pack* valable jusqu'en octobre 2027).
- **Risques principaux** : Saturation de l'API publique DINUM (mitigée par cache partagé 30 jours et régulation adaptative) ; évolution des règles Schematron AFNOR (mitigée par découplage du moteur de règles) ; qualité variable des PDF scannés (mitigée par bascule contrôlée vers extraction multimodale UE).
