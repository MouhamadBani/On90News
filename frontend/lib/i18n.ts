export type AppLang = "en" | "fr";

type CopyDictionary = {
  navHome: string;
  navSignals: string;
  heading: string;
  subheading: string;
  supportingLine: string;
  primaryCta: string;
  secondaryCta: string;
  searchPlaceholder: string;
  companyPlaceholder: string;
  searchResults: string;
  intelligenceResults: string;
  searchLabel: string;
  filterLabel: string;
  newSearch: string;
  update: string;
  searchFieldLabel: string;
  companyFieldLabel: string;
  analyze: string;
  noResultsTitle: string;
  noResultsMessageStart: string;
  noResultsMessageQuery: string;
  searchFailed: string;
  briefingUnavailable: string;
  rank: string;
  score: string;
  company: string;
  cluster: string;
  tierMix: string;
  unclustered: string;
  articles: string;
  sources: string;
  officialSource: string;
  tierPrefix: string;
  clusterCredibility: string;
  independentSources: string;
  reports: string;
  articleCredibility: string;
  rankingRationale: string;
  openSourceArticle: string;
  executiveBrief: string;
  officialSupport: string;
  evidenceItems: string;
  keySignals: string;
  credibilityLogic: string;
  tierMixLabel: string;
  uncertaintyNote: string;
  topSupportingSources: string;
  evidenceHighlights: string;
  evidenceArticles: string;
  stockMarketSnapshot: string;
  stockMarketFirst: string;
  globalCompaniesIndexed: string;
  marketCoverage: string;
  topTrackedCompanies: string;
  viewAllCompaniesHint: string;
  detectedKeywords: string;
  noKeywordsDetected: string;
  viewModeArticles: string;
  viewModeClusters: string;
  clusterIntelligence: string;
  noClustersTitle: string;
  noClustersMessage: string;
  matchedSignals: string;
  signalsHeading: string;
  signalsSubheading: string;
  signalsAutoRefresh: string;
  signalsLastRefresh: string;
  signalsRefreshing: string;
  signalsNoResults: string;
  signalsImpact: string;
  signalsIndependentSources: string;
  signalsWindow: string;
  signalsCredibilityPanel: string;
  marketCurveTitle: string;
  marketCurveSubtitle: string;
  marketCurveSource: string;
  marketCurveNoData: string;
  marketCurveFilterRequired: string;
  marketCurveNoCompany: string;
  actualStockNews: string;
  latestMarketStories: string;
  marketCurveRange: string;
  marketCurveAsOf: string;
  marketCurvePoints: string;
  marketRangeDaily: string;
  marketRangeAllTime: string;
  researchFocusTitle: string;
  researchFocusSubtitle: string;
  nlpKeywords: string;
  nlpFilters: string;
  listedOnlyLabel: string;
  globalScopeLabel: string;
  strictOfficialLabel: string;
  marketSymbolLabel: string;
  marketSearchCta: string;
  marketQuickWatch: string;
  marketLatestPrice: string;
  marketDayChange: string;
  marketHigh: string;
  marketLow: string;
  marketFocusLabel: string;
  marketAxisDate: string;
  marketAxisPrice: string;
  companyRiskPanel: string;
  operationalRisk: string;
  financialRisk: string;
  regulatoryRisk: string;
  reputationalRisk: string;
  alertsPanel: string;
  timelinePanel: string;
  impactLabel: string;
  contradictionLabel: string;
};

export const APP_COPY: Record<AppLang, CopyDictionary> = {
  en: {
    navHome: "Home",
    navSignals: "Signals",
    heading: "One90News",
    subheading: "Search credible signals across sources and turn noise into insight.",
    supportingLine: "Built for faster, clearer intelligence.",
    primaryCta: "Start searching",
    secondaryCta: "Explore signals",
    searchPlaceholder: "Search intelligence signals",
    companyPlaceholder: "Company filter (optional)",
    searchResults: "Search Results",
    intelligenceResults: "Intelligence Results",
    searchLabel: "Search",
    filterLabel: "Filter",
    newSearch: "New search",
    update: "Update",
    searchFieldLabel: "Search",
    companyFieldLabel: "Company filter",
    analyze: "Analyze",
    noResultsTitle: "No results yet",
    noResultsMessageStart:
      "Enter a query to retrieve intelligence, credibility signals, and evidence-backed reporting.",
    noResultsMessageQuery: "No matching intelligence records were found for this query.",
    searchFailed: "Search failed",
    briefingUnavailable: "Briefing unavailable",
    rank: "Rank",
    score: "Score",
    company: "Company",
    cluster: "Cluster",
    tierMix: "Tier mix",
    unclustered: "Unclustered",
    articles: "articles",
    sources: "sources",
    officialSource: "Official source",
    tierPrefix: "Tier",
    clusterCredibility: "Cluster credibility",
    independentSources: "Independent sources",
    reports: "Reports",
    articleCredibility: "Article credibility",
    rankingRationale: "Ranking rationale",
    openSourceArticle: "Open source article",
    executiveBrief: "Executive brief",
    officialSupport: "Official support",
    evidenceItems: "Evidence items",
    keySignals: "Key signals",
    credibilityLogic: "Credibility logic",
    tierMixLabel: "Tier mix",
    uncertaintyNote: "Uncertainty note",
    topSupportingSources: "Top supporting sources",
    evidenceHighlights: "Evidence highlights",
    evidenceArticles: "Evidence articles",
    stockMarketSnapshot: "Stock market snapshot",
    stockMarketFirst: "Pinned first for market context",
    globalCompaniesIndexed: "Global companies indexed",
    marketCoverage: "Market coverage",
    topTrackedCompanies: "Top tracked companies",
    viewAllCompaniesHint: "Use /companies for the full indexed universe.",
    detectedKeywords: "Detected keywords",
    noKeywordsDetected: "Type a focused query to extract keywords.",
    viewModeArticles: "Articles",
    viewModeClusters: "Clusters",
    clusterIntelligence: "Cluster intelligence",
    noClustersTitle: "No cluster groups",
    noClustersMessage: "No cluster-level signals are available for this query yet.",
    matchedSignals: "Matched signals",
    signalsHeading: "Live Signals",
    signalsSubheading: "Worldwide high-impact business signals across large and small companies, refreshed automatically.",
    signalsAutoRefresh: "Auto-refresh every minute",
    signalsLastRefresh: "Last data refresh",
    signalsRefreshing: "Refreshing hot signals...",
    signalsNoResults: "No live signals available yet. The engine will populate this feed as data arrives.",
    signalsImpact: "Impact",
    signalsIndependentSources: "Independent sources",
    signalsWindow: "Coverage window",
    signalsCredibilityPanel: "Credibility context",
    marketCurveTitle: "Market curve",
    marketCurveSubtitle: "Live public market data (Yahoo Finance, optional Stooq fallback)",
    marketCurveSource: "Source",
    marketCurveNoData: "Market curve data is temporarily unavailable.",
    marketCurveFilterRequired: "Use the company filter to load a stock curve.",
    marketCurveNoCompany: "No listed company match was found for this filter.",
    actualStockNews: "Actual stock news",
    latestMarketStories: "Latest market stories",
    marketCurveRange: "Range",
    marketCurveAsOf: "As of",
    marketCurvePoints: "Points",
    marketRangeDaily: "Daily",
    marketRangeAllTime: "All Time",
    researchFocusTitle: "Research focus",
    researchFocusSubtitle: "NLP-enforced query scope for listed global companies and official signals.",
    nlpKeywords: "Research keywords",
    nlpFilters: "NLP filters",
    listedOnlyLabel: "Listed companies only",
    globalScopeLabel: "Global scope",
    strictOfficialLabel: "Official sources only",
    marketSymbolLabel: "Ticker or company",
    marketSearchCta: "Load",
    marketQuickWatch: "Quick watch",
    marketLatestPrice: "Latest",
    marketDayChange: "Change",
    marketHigh: "High",
    marketLow: "Low",
    marketFocusLabel: "Focus",
    marketAxisDate: "Date",
    marketAxisPrice: "Price (USD)",
    companyRiskPanel: "Company risk outlook",
    operationalRisk: "Operational",
    financialRisk: "Financial",
    regulatoryRisk: "Regulatory",
    reputationalRisk: "Reputational",
    alertsPanel: "Triggered alerts",
    timelinePanel: "Event evolution timeline",
    impactLabel: "Impact",
    contradictionLabel: "Contradiction"
  },
  fr: {
    navHome: "Accueil",
    navSignals: "Signaux",
    heading: "One90News",
    subheading: "Recherchez des signaux crédibles dans les sources et transformez le bruit en insight.",
    supportingLine: "Conçu pour une intelligence plus rapide et plus claire.",
    primaryCta: "Commencer la recherche",
    secondaryCta: "Explorer les signaux",
    searchPlaceholder: "Rechercher des signaux d'intelligence",
    companyPlaceholder: "Filtre entreprise (optionnel)",
    searchResults: "Résultats de recherche",
    intelligenceResults: "Résultats d'intelligence",
    searchLabel: "Recherche",
    filterLabel: "Filtre",
    newSearch: "Nouvelle recherche",
    update: "Mettre à jour",
    searchFieldLabel: "Recherche",
    companyFieldLabel: "Filtre entreprise",
    analyze: "Analyser",
    noResultsTitle: "Aucun résultat",
    noResultsMessageStart:
      "Saisissez une requête pour obtenir des signaux, des scores de crédibilité et des preuves.",
    noResultsMessageQuery: "Aucun signal correspondant n'a été trouvé pour cette requête.",
    searchFailed: "Échec de la recherche",
    briefingUnavailable: "Briefing indisponible",
    rank: "Rang",
    score: "Score",
    company: "Entreprise",
    cluster: "Cluster",
    tierMix: "Mix des niveaux",
    unclustered: "Sans cluster",
    articles: "articles",
    sources: "sources",
    officialSource: "Source officielle",
    tierPrefix: "Niveau",
    clusterCredibility: "Crédibilité du cluster",
    independentSources: "Sources indépendantes",
    reports: "Rapports",
    articleCredibility: "Crédibilité de l'article",
    rankingRationale: "Raison du classement",
    openSourceArticle: "Ouvrir l'article source",
    executiveBrief: "Briefing exécutif",
    officialSupport: "Soutien officiel",
    evidenceItems: "Éléments de preuve",
    keySignals: "Signaux clés",
    credibilityLogic: "Logique de crédibilité",
    tierMixLabel: "Mix des niveaux",
    uncertaintyNote: "Note d'incertitude",
    topSupportingSources: "Principales sources de soutien",
    evidenceHighlights: "Points de preuve",
    evidenceArticles: "Articles de preuve",
    stockMarketSnapshot: "Apercu du marche boursier",
    stockMarketFirst: "Affiche en premier pour le contexte marche",
    globalCompaniesIndexed: "Entreprises mondiales indexees",
    marketCoverage: "Couverture de marche",
    topTrackedCompanies: "Principales entreprises suivies",
    viewAllCompaniesHint: "Utilisez /companies pour l'univers complet indexe.",
    detectedKeywords: "Mots-cles detectes",
    noKeywordsDetected: "Saisissez une requete ciblee pour extraire les mots-cles.",
    viewModeArticles: "Articles",
    viewModeClusters: "Clusters",
    clusterIntelligence: "Intelligence par cluster",
    noClustersTitle: "Aucun cluster",
    noClustersMessage: "Aucun signal de cluster n'est disponible pour cette requete.",
    matchedSignals: "Signaux correspondants",
    signalsHeading: "Signaux en direct",
    signalsSubheading: "Signaux business mondiaux a fort impact pour grandes et petites entreprises, mis a jour automatiquement.",
    signalsAutoRefresh: "Mise a jour automatique chaque minute",
    signalsLastRefresh: "Dernier rafraichissement",
    signalsRefreshing: "Rafraichissement des signaux chauds...",
    signalsNoResults: "Aucun signal en direct pour le moment. Le flux se remplit des que les donnees arrivent.",
    signalsImpact: "Impact",
    signalsIndependentSources: "Sources independantes",
    signalsWindow: "Fenetre de couverture",
    signalsCredibilityPanel: "Contexte de credibilite",
    marketCurveTitle: "Courbe du marche",
    marketCurveSubtitle: "Donnees publiques en direct (Yahoo Finance, fallback Stooq optionnel)",
    marketCurveSource: "Source",
    marketCurveNoData: "Les donnees de courbe de marche sont temporairement indisponibles.",
    marketCurveFilterRequired: "Utilisez le filtre entreprise pour charger une courbe boursiere.",
    marketCurveNoCompany: "Aucune societe cotee ne correspond a ce filtre.",
    actualStockNews: "Actualites boursieres reelles",
    latestMarketStories: "Dernieres actualites du marche",
    marketCurveRange: "Periode",
    marketCurveAsOf: "Mise a jour",
    marketCurvePoints: "Points",
    marketRangeDaily: "Journalier",
    marketRangeAllTime: "Tout temps",
    researchFocusTitle: "Focus de recherche",
    researchFocusSubtitle: "Perimetre NLP applique aux societes cotees mondiales et aux signaux officiels.",
    nlpKeywords: "Mots-cles recherches",
    nlpFilters: "Filtres NLP",
    listedOnlyLabel: "Societes cotees uniquement",
    globalScopeLabel: "Portee mondiale",
    strictOfficialLabel: "Sources officielles uniquement",
    marketSymbolLabel: "Ticker ou entreprise",
    marketSearchCta: "Charger",
    marketQuickWatch: "Suivi rapide",
    marketLatestPrice: "Dernier",
    marketDayChange: "Variation",
    marketHigh: "Haut",
    marketLow: "Bas",
    marketFocusLabel: "Focus",
    marketAxisDate: "Date",
    marketAxisPrice: "Prix (USD)",
    companyRiskPanel: "Vue risque entreprise",
    operationalRisk: "Operationnel",
    financialRisk: "Financier",
    regulatoryRisk: "Reglementaire",
    reputationalRisk: "Reputation",
    alertsPanel: "Alertes declenchees",
    timelinePanel: "Chronologie d'evolution d'evenement",
    impactLabel: "Impact",
    contradictionLabel: "Contradiction"
  }
};

export function normalizeLang(value: string | undefined | null): AppLang {
  return value === "fr" ? "fr" : "en";
}

export function localizeConfidenceLabel(label: string, lang: AppLang): string {
  if (lang !== "fr") {
    return label;
  }

  const mapping: Record<string, string> = {
    Low: "Faible",
    Moderate: "Moderee",
    High: "Elevee",
    "Very High": "Tres elevee"
  };
  return mapping[label] ?? label;
}
