// Distribution sur les k prochains bits (les etats suivants) a partir de l'etat courant x.
fn distribution_etat_suivant(x: &str, k: usize) -> Option<Distribution> {
    let compatibles: Vec<(&'static str, num_rational::Ratio<i64>)> = poids()
        .iter()
        .filter(|(motif, _)| {
            (0..x.len()).all(|i| motif.as_bytes()[i % motif.len()] == x.as_bytes()[i])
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
            .map(|j| motif.as_bytes()[(x.len() + j) % motif.len()] as char)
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

for x in ["00", "01", "000", "101", "110"] {
    println!(
        "x = {:>3}  ->  distribution sur les 2 bits suivants : {}",
        x,
        texte_distribution(&distribution_etat_suivant(x, 2))
    );
};
