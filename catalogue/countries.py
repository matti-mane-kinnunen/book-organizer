"""Today's names for the countries that Wikidata has as citizenships (D30)."""

# Another name of the same country.
SAME = {
    'China': ["People's Republic of China", 'Republic of China'],
    'Denmark': ['Kingdom of Denmark'],
    'Ireland': ['Republic of Ireland', 'Irish Free State'],
    'Netherlands': ['Kingdom of the Netherlands'],
    'United Kingdom': ['England', 'Scotland', 'Wales', 'Northern Ireland'],
}
# Old states that are mostly in one country of today.
OLD = {
    'Austria': ['Archduchy of Austria', 'First Republic of Austria'],
    'China': ['Eastern Han', 'Western Han', 'Eastern Wu', 'Later Tang', 'Later Zhao', 'Lu', 'Qi', 'Wu'],
    'Egypt': ['United Arab Republic'],
    'Finland': ['Grand Duchy of Finland'],
    'France': ['First French Empire', 'French First Republic', 'Kingdom of France', 'Vichy France'],
    'Germany': [
        'Duchy of Saxe-Weimar', 'Duchy of Saxe-Weimar-Eisenach', 'East Germany', 'Electorate of Saxony',
        'Free City of Danzig', 'Free Imperial City of Frankfurt', 'German Confederation',
        'German Empire', 'German Reich', 'Grand Duchy of Baden', 'Grand Duchy of Oldenburg',
        'Grand Duchy of Saxe-Weimar-Eisenach', 'Holy Roman Empire', 'Kingdom of Bavaria',
        'Kingdom of Hanover', 'Kingdom of Prussia', 'Kingdom of Saxony', 'Kingdom of Württemberg',
        'Nazi Germany', 'North German Confederation', 'Prussia', 'Weimar Republic', 'West Germany',
    ],
    'Greece': [
        'Ancient Greece', 'Classical Athens', 'Halicarnassus', 'Kingdom of Greece', 'Mytilene', 'Sicyon',
        'Sparta',
    ],
    'Iceland': ['Kingdom of Iceland'],
    'India': ['Dominion of India'],
    'Iran': ['Pahlavi Iran', 'Sublime State of Persia'],
    'Ireland': ['Kingdom of Ireland'],
    'Italy': [
        'Ancient Rome', 'Grand Duchy of Tuscany', 'Kingdom of Italy', 'Kingdom of Sardinia',
        'Papal States', 'Republic of Florence', 'Republic of Venice', 'Roman Empire', 'Roman Republic',
    ],
    'Japan': ['Empire of Japan'],
    'New Zealand': ['Colony of New Zealand'],
    'Poland': ["Polish People's Republic", 'Second Polish Republic'],
    'Portugal': ['Kingdom of Portugal'],
    'Romania': ['Kingdom of Romania', 'Socialist Republic of Romania'],
    'South Africa': ['Union of South Africa'],
    'Spain': ['Crown of Castile', 'Francoist Spain', 'Second Spanish Republic', 'Spanish Empire'],
    'United Kingdom': ['Kingdom of England', 'Kingdom of Great Britain', 'Kingdom of Scotland'],
}  # fmt: skip
# Old states that are many countries today. The first one is used, unless the person also has
# one of the others: Kafka was a citizen of Austria-Hungary and of Czechoslovakia.
SPLIT = {
    'Austrian Empire': ['Austria', 'Czech Republic', 'Hungary', 'Poland', 'Italy', 'Ukraine'],
    'Austria–Hungary': [
        'Austria', 'Hungary', 'Czech Republic', 'Slovakia', 'Poland', 'Croatia', 'Romania', 'Ukraine',
        'Slovenia', 'Italy',
    ],
    'British Raj': ['India', 'Pakistan', 'Bangladesh'],
    'Cisleithania': ['Austria', 'Czech Republic', 'Poland', 'Ukraine', 'Slovenia', 'Italy'],
    'Czechoslovakia': ['Czech Republic', 'Slovakia'],
    'Ottoman Empire': ['Turkey', 'Greece', 'Bulgaria', 'Lebanon', 'Syria', 'Israel', 'Armenia'],
    'Russian Empire': [
        'Russia', 'Finland', 'Estonia', 'Latvia', 'Lithuania', 'Poland', 'Belarus', 'Ukraine', 'Georgia',
        'Armenia',
    ],
    'Soviet Union': [
        'Russia', 'Estonia', 'Latvia', 'Lithuania', 'Belarus', 'Ukraine', 'Moldova', 'Georgia', 'Armenia',
        'Azerbaijan', 'Kazakhstan', 'Kyrgyzstan', 'Uzbekistan',
    ],
    'United Kingdom of Great Britain and Ireland': ['United Kingdom', 'Ireland'],
}  # fmt: skip
SPLIT['Austria-Hungary'] = SPLIT['Austria–Hungary']
SPLIT['Russian Republic'] = SPLIT['Tsardom of Russia'] = SPLIT['Russian Empire']
SPLIT['Russian Soviet Federative Socialist Republic'] = SPLIT['Soviet Union']
SPLIT['Russian Socialist Federative Soviet Republic'] = SPLIT['Soviet Union']

TODAY = {old: new for names in (SAME, OLD) for new, olds in names.items() for old in olds}
NO_COUNTRY = {'statelessness', 'stateless person'}


def today(names):
    """['Kingdom of Saxony', 'Switzerland'] -> ['Germany', 'Switzerland']."""
    found = {_today(name) for name in names if name not in SPLIT and name not in NO_COUNTRY}
    # Czechoslovakia first, because it tells more than Austria-Hungary.
    for name in sorted(set(names) & SPLIT.keys(), key=lambda name: len(SPLIT[name])):
        if not found & set(SPLIT[name]):
            found.add(SPLIT[name][0])
    return sorted(found)


def _today(name):
    if name.endswith(' dynasty'):
        return 'China'
    if name.endswith(' of Egypt'):
        return 'Egypt'
    return TODAY.get(name, name)
