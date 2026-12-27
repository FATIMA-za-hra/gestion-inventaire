// Traductions : "français": ["anglais", "arabe"]
const mots = {
  "Gestion du stock":["Stock management","إدارة المخزون"],
  "Articles":["Items","المواد"], "Catégories":["Categories","الفئات"],
  "Mouvements":["Movements","الحركات"], "État du stock":["Stock status","حالة المخزون"],
  "+ Nouvel article":["+ New item","+ مادة جديدة"], "Nouvel article":["New item","مادة جديدة"],
  "Modifier un article":["Edit item","تعديل مادة"],
  "+ Nouveau mouvement":["+ New movement","+ حركة جديدة"], "Nouveau mouvement":["New movement","حركة جديدة"],
  "Référence":["Reference","المرجع"], "Nom":["Name","الاسم"], "Catégorie":["Category","الفئة"],
  "Description":["Description","الوصف"], "Stock initial":["Initial stock","المخزون الأولي"],
  "Stock de sécurité":["Safety stock","مخزون الأمان"], "Prix":["Price","الثمن"],
  "Enregistrer":["Save","حفظ"], "Fermer":["Close","إغلاق"], "Recherche":["Search","بحث"],
  "Filtres":["Filters","التصفية"], "Filtrer":["Filter","تصفية"], "Effacer":["Clear","مسح"],
  "Toutes":["All","الكل"], "Tous":["All","الكل"], "État":["State","الحالة"], "Stock":["Stock","المخزون"],
  "Actions":["Actions","الإجراءات"], "Modifier":["Edit","تعديل"], "Désactiver":["Disable","تعطيل"],
  "Rechercher une catégorie":["Search a category","البحث عن فئة"], "Renommer":["Rename","إعادة التسمية"],
  "Nouveau nom":["New name","الاسم الجديد"],
  "Pour créer une catégorie, ajoutez un article qui la porte.":["To create a category, add an item that uses it.","لإنشاء فئة، أضف مادة تحمل اسمها."],
  "Article":["Item","المادة"], "Type":["Type","النوع"], "Quantité":["Quantity","الكمية"],
  "Motif":["Reason","السبب"], "Statut":["Status","الوضعية"], "Du":["From","من"], "Au":["To","إلى"],
  "Date":["Date","التاريخ"], "Annulation":["Cancellation","الإلغاء"], "Annuler":["Cancel","إلغاء"],
  "Entrée":["Entry","دخول"], "Sortie":["Exit","خروج"], "ENTREE":["ENTRY","دخول"], "SORTIE":["EXIT","خروج"],
  "VALIDE":["VALID","مقبولة"], "ANNULE":["CANCELLED","ملغاة"], "NORMAL":["NORMAL","عادي"],
  "STOCK_FAIBLE":["LOW STOCK","مخزون ضعيف"], "RUPTURE":["OUT OF STOCK","نفاد المخزون"],
  "Stock à la date":["Stock on date","المخزون بتاريخ"],
  "Précédent":["Previous","السابق"], "Suivant":["Next","التالي"],
  "Stock insuffisant.":["Not enough stock.","المخزون غير كاف."],
  "Mouvement enregistré.":["Movement saved.","تم حفظ الحركة."]
};

if (langue !== "fr") {
  const i = langue === "en" ? 0 : 1;
  // garder la vraie valeur des listes avant de traduire
  document.querySelectorAll("option:not([value])").forEach(o => o.value = o.textContent);
  const parcours = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (parcours.nextNode()) {
    const noeud = parcours.currentNode, mot = noeud.textContent.trim();
    if (mots[mot] && !noeud.parentElement.closest("script,#choixLangue"))
      noeud.textContent = noeud.textContent.replace(mot, mots[mot][i]);
  }
  document.querySelectorAll("[placeholder]").forEach(e => {
    if (mots[e.placeholder]) e.placeholder = mots[e.placeholder][i];
  });
}