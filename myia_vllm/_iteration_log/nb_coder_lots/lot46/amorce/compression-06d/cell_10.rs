// Nombre de distributions distinctes sur les k prochains signes, selon la
// longueur maximale L des histoires engendrees par la classe finie.
fn distribution_k(h: &str, k: usize) -> Option<Distribution> {
    let compatibles: Vec<(&'static str, num_rational::Ratio<i64>)> = poids()
        .iter()
        .filter(|(motif, _)| {
            (0..h.len()).all(|i| motif.as_bytes()[i % motif.len()] == h.as_bytes()[i])
        })
        .cloned()
        .collect();
    if compatibles.is_empty() {
        return None;
    }
    let mut total = num_rational::Ratio::new(0, 1);
    for (_, p) in &compatibles {
        total = total + p.clone();
    }
    let mut distribution: Distribution = Vec::new();
    for (motif, p) in &compatibles {
        let suivant: String = (0..k)
            .map(|j| motif.as_bytes()[(h.len() + j) % motif.len()] as char)
            .collect();
        let part = p.clone() / total.clone();
        match distribution.iter_mut().find(|(cle, _)| *cle == suivant) {
            Some(entree) => entree.1 = entree.1.clone() + part,
            None => distribution.push((suivant, part)),
        }
    }
    distribution.sort_by(|a, b| a.0.cmp(&b.0));
    Some(distribution)
}

// Les histoires engendrees par la classe, de longueur 1 a max_longueur.
fn histoires_engendrees(max_longueur: usize) -> Vec<String> {
    let mut histoires: Vec<String> = Vec::new();
    for longueur in 1..=max_longueur {
        for numero in 0..(1usize << longueur) {
            let h = format!("{:0width$b}", numero, width = longueur);
            if distribution_k(&h, 1).is_some() {
                histoires.push(h);
            }
        }
    }
    histoires
}

// Le nombre de distributions distinctes sur les k prochains signes.
fn nombre_distinctes(histoires: &[String], k: usize) -> usize {
    let mut vues: Vec<Distribution> = Vec::new();
    for h in histoires {
        if let Some(vue) = distribution_k(h, k) {
            if !vues.contains(&vue) {
                vues.push(vue);
            }
        }
    }
    vues.len()
}

println!(
    "h = 001, k = 2 : {}",
    texte_distribution(&distribution_k("001", 2))
);
println!(
    "h = 011, k = 2 : {}",
    texte_distribution(&distribution_k("011", 2))
);
println!();
println!("Histoires (longueur <= L) | k = 1 | k = 2 | k = 3 | k = 4 | k = 24");
for max_longueur in [4usize, 5, 8] {
    let histoires = histoires_engendrees(max_longueur);
    let mut comptes: Vec<usize> = Vec::new();
    for k in [1usize, 2, 3, 4, 24] {
        comptes.push(nombre_distinctes(&histoires, k));
    }
    println!(
        "  {} ({} histoires)                | {}",
        max_longueur,
        histoires.len(),
        comptes
            .iter()
            .map(|c| c.to_string())
            .collect::<Vec<_>>()
            .join(" | ")
    );
}

// Pour L = 4, l'avenir entier distingue les 30 histoires ; pour L = 8, les
// groupes confondus a k = 24 partagent tous un suffixe commun.
assert!(histoires_engendrees(4).len() == 30);
assert!(nombre_distinctes(&histoires_engendrees(4), 24) == 30);
let mut groupes: Vec<(Distribution, Vec<String>)> = Vec::new();
for h in histoires_engendrees(8) {
    if let Some(vue) = distribution_k(&h, 24) {
        let position = groupes.iter().position(|(cle, _)| *cle == vue);
        match position {
            Some(i) => groupes[i].1.push(h),
            None => groupes.push((vue, vec![h])),
        }
    }
}
for (_, histoires) in &groupes {
    if histoires.len() > 1 {
        let mut suffixe = histoires[0].clone();
        for autre in &histoires[1..] {
            while !autre.ends_with(&suffixe) {
                suffixe = suffixe.chars().skip(1).collect();
            }
        }
        assert!(!suffixe.is_empty());
    }
}
println!();
println!("k = 1 : 16 distributions pour 30 histoires (L = 4) — le prochain signe seul ne distingue pas.");
println!("k = 24 : 30 distributions pour 30 histoires (L = 4) — l'avenir entier distingue encore.");
println!("k = 24, L = 8 : des collisions existent, toujours sur les signes les plus anciens.");
