// Melange borne : probabilite du prochain signe 1, apres l'histoire h.
fn melange(h: &str) -> Option<num_rational::Ratio<i64>> {
    let compatibles: Vec<(&'static str, num_rational::Ratio<i64>)> = poids()
        .iter()
        .filter(|(motif, _)| {
            (0..h.len()).all(|i| motif.as_bytes()[i % motif.len()] == h.as_bytes()[i])
        })
        .cloned()
        .collect();
    if compatibles.is_empty() {
        return None; // h n'est engendre par aucun programme de la classe
    }
    let mut total = num_rational::Ratio::new(0, 1);
    for (_, p) in &compatibles {
        total = total + p.clone();
    }
    let mut numerateur = num_rational::Ratio::new(0, 1);
    for (motif, p) in &compatibles {
        if motif.as_bytes()[h.len() % motif.len()] == b'1' {
            numerateur = numerateur + p.clone();
        }
    }
    Some(numerateur / total)
}

// Tableau de prediction pour toutes les histoires de longueur 1 a 4.
for longueur in 1..5usize {
    for numero in 0..(1usize << longueur) {
        let h = format!("{:0width$b}", numero, width = longueur);
        println!(
            "h = {:>4}  ->  P(prochain = 1 | h) = {}",
            h,
            texte_fraction(melange(&h))
        );
    }
};
