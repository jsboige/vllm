:dep num-rational = "0.4"

// Classe finie de programmes periodiques : motif de longueur 1 a 4, a periode minimale.
// Score a priori 2^-|s| (longueur du motif) ; les motifs ne sont pas un code prefixe
// ("0" est prefixe de "01"), donc Kraft ne s'applique pas : on normalise en probabilites.

use num_rational::Ratio;
use std::sync::OnceLock;

// Une distribution : les etats suivants, tries, avec leur probabilite exacte.
type Distribution = Vec<(String, Ratio<i64>)>;

// Plus petite periode de s : le plus petit p tel que s se repete par blocs de p.
fn periode_minimale(s: &str) -> usize {
    let octets = s.as_bytes();
    for p in 1..=s.len() {
        if s.len() % p == 0 && octets.chunks(p).all(|bloc| bloc == &octets[..p]) {
            return p;
        }
    }
    s.len()
}

// Les motifs de la classe, dans l'ordre trie.
fn motifs() -> &'static Vec<&'static str> {
    static MOTIFS: OnceLock<Vec<&'static str>> = OnceLock::new();
    MOTIFS.get_or_init(|| {
        let mut collected: Vec<&'static str> = Vec::new();
        for longueur in 1..5usize {
            for numero in 0..(1usize << longueur) {
                let motif = format!("{:0width$b}", numero, width = longueur);
                if periode_minimale(&motif) == longueur {
                    collected.push(Box::leak(motif.into_boxed_str()));
                }
            }
        }
        collected.sort();
        collected
    })
}

// Le score a priori d'un motif : 2^-|s|.
fn score(motif: &str) -> Ratio<i64> {
    Ratio::new(1, 1i64 << motif.len())
}

// La somme des scores bruts.
fn total_scores() -> Ratio<i64> {
    let mut total = Ratio::new(0, 1);
    for motif in motifs().iter() {
        total = total + score(motif);
    }
    total
}

// Les poids normalises : score du motif divise par la somme des scores.
fn poids() -> &'static Vec<(&'static str, Ratio<i64>)> {
    static POIDS: OnceLock<Vec<(&'static str, Ratio<i64>)>> = OnceLock::new();
    POIDS.get_or_init(|| {
        let total = total_scores();
        motifs()
            .iter()
            .map(|motif| (*motif, score(motif) / total.clone()))
            .collect()
    })
}

// La somme des poids normalises.
fn somme_poids() -> Ratio<i64> {
    let mut total = Ratio::new(0, 1);
    for (_, p) in poids().iter() {
        total = total + p.clone();
    }
    total
}

// La forme ecrite d'une fraction exacte : le quotient, ou None quand il n'y a pas de melange.
fn texte_fraction(valeur: Option<Ratio<i64>>) -> String {
    match valeur {
        Some(fraction) => format!("{}", fraction),
        None => "None".to_string(),
    }
}

// La forme ecrite d'une distribution : les paires triees, chaque fraction avec son nom de type.
fn texte_distribution(distribution: &Option<Distribution>) -> String {
    match distribution {
        None => "None".to_string(),
        Some(paires) => {
            let morceaux: Vec<String> = paires
                .iter()
                .map(|(cle, fraction)| {
                    format!("'{}': Fraction({}, {})", cle, fraction.numer(), fraction.denom())
                })
                .collect();
            format!("{{{}}}", morceaux.join(", "))
        }
    }
}

let liste_motifs: Vec<String> = motifs().iter().map(|motif| format!("'{}'", motif)).collect();
println!(
    "{} programmes distincts : [{}]",
    motifs().len(),
    liste_motifs.join(", ")
);
println!(
    "Somme des scores bruts 2^-|s| : {} (motifs non prefixe-free : pas de Kraft)",
    total_scores()
);
println!("Somme des poids normalises : {}", somme_poids());
assert!(somme_poids() == Ratio::new(1, 1));
