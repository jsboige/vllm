// Adapté de la table MIT du projet O1 ; notice de licence en fin de carnet.
const ORDRE: [&str; 8] = ["DC", "EC", "PO", "TPP", "NTPP", "TPPi", "NTPPi", "EQ"];
const LIGNES: [(&str, [&str; 8]); 8] = [
    ("DC", ["*", "DC EC PO TPP NTPP", "DC EC PO TPP NTPP", "DC EC PO TPP NTPP", "DC EC PO TPP NTPP", "DC", "DC", "DC"]),
    ("EC", ["DC EC PO TPPi NTPPi", "DC EC PO TPP TPPi EQ", "DC EC PO TPP NTPP", "EC PO TPP NTPP", "PO TPP NTPP", "DC EC", "DC", "EC"]),
    ("PO", ["DC EC PO TPPi NTPPi", "DC EC PO TPPi NTPPi", "*", "PO TPP NTPP", "PO TPP NTPP", "DC EC PO TPPi NTPPi", "DC EC PO TPPi NTPPi", "PO"]),
    ("TPP", ["DC", "DC EC", "DC EC PO TPP NTPP", "TPP NTPP", "NTPP", "DC EC PO TPP TPPi EQ", "DC EC PO TPPi NTPPi", "TPP"]),
    ("NTPP", ["DC", "DC", "DC EC PO TPP NTPP", "NTPP", "NTPP", "DC EC PO TPP NTPP", "*", "NTPP"]),
    ("TPPi", ["DC EC PO TPPi NTPPi", "EC PO TPPi NTPPi", "PO TPPi NTPPi", "PO TPP TPPi EQ", "PO TPP NTPP", "TPPi NTPPi", "NTPPi", "TPPi"]),
    ("NTPPi", ["DC EC PO TPPi NTPPi", "PO TPPi NTPPi", "PO TPPi NTPPi", "PO TPPi NTPPi", "PO TPP NTPP TPPi NTPPi EQ", "NTPPi", "NTPPi", "NTPPi"]),
    ("EQ", ["DC", "EC", "PO", "TPP", "NTPP", "TPPi", "NTPPi", "EQ"]),
];

// La table de composition : une entrée par paire ordonnée de relations.
type Table = HashMap<(&'static str, &'static str), Relations>;

fn table() -> &'static Table {
    static TABLE: OnceLock<Table> = OnceLock::new();
    TABLE.get_or_init(|| {
        let mut composee: Table = HashMap::new();
        for &(a, ligne) in LIGNES.iter() {
            for (&b, cellule) in ORDRE.iter().zip(ligne.iter()) {
                let valeur = if *cellule == "*" {
                    relations()
                } else {
                    cellule.split_whitespace().collect()
                };
                composee.insert((a, b), valeur);
            }
        }
        composee
    })
}

assert!(table().len() == 64 && table().values().all(|v| !v.is_empty() && v.is_subset(&relations())));
assert!(RELATIONS.iter().all(|r| table()[&("EQ", *r)] == ensemble(&[r]) && table()[&(*r, "EQ")] == ensemble(&[r])));
assert!(RELATIONS.iter().all(|a| RELATIONS.iter().all(|b| {
    table()[&(*a, *b)].iter().map(|x| converse()[*x]).collect::<Relations>() == table()[&(converse()[*b], converse()[*a])]
})));
println!("Table : {} compositions ; identité et converse vérifiées.", table().len());
println!("TPP composé avec TPP : {}", liste_triee(&table()[&("TPP", "TPP")]));
