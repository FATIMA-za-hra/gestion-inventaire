// Thème (les variables "theme" et "langue" viennent de base.html)
btnTheme.textContent = theme === "sombre" ? "☀️" : "🌙";
btnTheme.onclick = () => {
  localStorage.setItem("theme", theme === "sombre" ? "clair" : "sombre");
  location.reload();
};
// Langue
choixLangue.value = langue;
choixLangue.onchange = () => {
  localStorage.setItem("langue", choixLangue.value);
  location.reload();
};

// Tableaux découpés en pages de 8 lignes
document.querySelectorAll("table").forEach(table => {
  const lignes = [...table.rows].slice(1), total = Math.ceil(lignes.length / 8);
  if (total < 2) return;
  let page = 0;
  const barre = document.createElement("div");
  barre.className = "pages";
  barre.innerHTML = '<button class="gris">Précédent</button><span></span><button class="gris">Suivant</button>';
  table.after(barre);
  const [avant, texte, apres] = barre.children;
  function afficher() {
    lignes.forEach((l, i) => l.hidden = Math.floor(i / 8) !== page);
    texte.textContent = (page + 1) + " / " + total;
    avant.disabled = page === 0;
    apres.disabled = page === total - 1;
  }
  avant.onclick = () => { page--; afficher(); };
  apres.onclick = () => { page++; afficher(); };
  afficher();
});