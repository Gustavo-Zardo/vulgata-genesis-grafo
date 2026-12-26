"""Passagens dos homônimos (cópia de tools/pessoas.HOMONIMOS, só id, passagens e ordem; a Pipe não leva tools/).
Usada para completar os trechos dos perfis por código (decisão do usuário, 2026-12-19, C3): um versículo com o nome só
conta para o id cuja passagem o contém. tests/test_frater_trechos_ordem.py confere a igualdade com tools/pessoas.py."""
import re

PASSAGENS = {
    'Henoch': [
        ('Henoch@Gen4:17', ['Genesis 4:17-24'], None),
        ('Henoch@Gen5:18', ['Genesis 5:18-24'], None),
        ('Henoch@Gen25:4', ['Genesis 25:4'], None),
        ('Henoch@Gen46:9', ['Genesis 46:9'], None),
    ],
    'Lamech': [
        ('Lamech@Gen4:18', ['Genesis 4:18-24'], None),
        ('Lamech@Gen5:25', ['Genesis 5:25-31'], None),
    ],
    'Hevila': [
        ('Hevila@Gen10:7', ['Genesis 10:7'], None),
        ('Hevila@Gen10:29', ['Genesis 10:26-29'], None),
        ('Hevila@Gen25:18', ['Genesis 25:18'], None),
    ],
    'Saba': [
        ('Saba@Gen10:7#1', ['Genesis 10:7'], 1),
        ('Saba@Gen10:7#2', ['Genesis 10:7'], 2),
        ('Saba@Gen10:28', ['Genesis 10:26-29'], None),
        ('Saba@Gen25:3', ['Genesis 25:3'], None),
    ],
    'Nachor': [
        ('Nachor@Gen11:22', ['Genesis 11:22-25'], None),
        ('Nachor@Gen11:26', ['Genesis 11:26-29', 'Genesis 22:20-24', 'Genesis 24:10-24', 'Genesis 24:47', 'Genesis 29:5', 'Genesis 31:53'], None),
    ],
    'Ada': [
        ('Ada@Gen4:19', ['Genesis 4:19-23'], None),
        ('Ada@Gen36:2', ['Genesis 36:2-16'], None),
    ],
    'Thamna': [
        ('Thamna@Gen36:12', ['Genesis 36:12'], None),
        ('Thamna@Gen36:22', ['Genesis 36:22'], None),
        ('Thamna@Gen38:12', ['Genesis 38:12-14'], None),
    ],
    'Pharao': [
        ('Pharao@Gen12:15', ['Genesis 12:15-20'], None),
        ('Pharao@Gen37:36', ['Genesis 37:36', 'Genesis 39:1-99', 'Genesis 40:1-99', 'Genesis 41:1-99', 'Genesis 42:1-99', 'Genesis 43:1-99', 'Genesis 44:1-99', 'Genesis 45:1-99', 'Genesis 46:1-99', 'Genesis 47:1-99', 'Genesis 48:1-99', 'Genesis 49:1-99', 'Genesis 50:1-99'], None),
    ],
    'Bela': [
        ('Bela@Gen36:32', ['Genesis 36:32-33'], None),
        ('Bela@Gen46:21', ['Genesis 46:21'], None),
    ],
    'Dadan': [
        ('Dadan@Gen10:7', ['Genesis 10:7'], None),
        ('Dadan@Gen25:3', ['Genesis 25:3'], None),
    ],
    'Heber': [
        ('Heber@Gen10:21', ['Genesis 10:21-25', 'Genesis 11:14-17'], None),
        ('Heber@Gen46:17', ['Genesis 46:17'], None),
    ],
    'Hesron': [
        ('Hesron@Gen46:9', ['Genesis 46:9'], None),
        ('Hesron@Gen46:12', ['Genesis 46:12'], None),
    ],
    'Zara': [
        ('Zara@Gen36:13', ['Genesis 36:13', 'Genesis 36:17'], None),
        ('Zara@Gen38:30', ['Genesis 38:30', 'Genesis 46:12'], None),
        ('Zara@Gen36:33', ['Genesis 36:33'], None),
    ],
    'Ana': [
        ('Ana', ['Genesis 36:2', 'Genesis 36:14', 'Genesis 36:18', 'Genesis 36:24-25'], None),
        ('Ana@Gen36:20', ['Genesis 36:20', 'Genesis 36:29'], None),
    ],
    'Seir': [
        ('Seir@Gen14:6', ['Genesis 14:6', 'Genesis 32:3', 'Genesis 33:14', 'Genesis 33:16', 'Genesis 36:8-9', 'Genesis 36:30'], None),
        ('Seir@Gen36:20', ['Genesis 36:20-21'], None),
    ],
    'Elon': [
        ('Elon@Gen26:34', ['Genesis 26:34', 'Genesis 36:2'], None),
        ('Elon', ['Genesis 46:14'], None),
    ],
    'Sue': [
        ('Sue', ['Genesis 25:2'], None),
        ('Sue@Gen38:2', ['Genesis 38:2', 'Genesis 38:12'], None),
    ],
    'Jobab': [
        ('Jobab', ['Genesis 10:29'], None),
        ('Jobab@Gen36:33', ['Genesis 36:33-34'], None),
    ],
    'Aram': [
        ('Aram', ['Genesis 10:22-23'], None),
        ('Aram@Gen36:28', ['Genesis 36:28'], None),
    ],
    'Hus': [
        ('Hus@Gen22:21', ['Genesis 22:21'], None),
        ('Hus@Gen36:28', ['Genesis 36:28'], None),
    ],
    'Dison': [
        ('Dison', ['Genesis 36:21', 'Genesis 36:26', 'Genesis 36:30'], None),
        ('Dison@Gen36:25', ['Genesis 36:25'], None),
    ],
    'Sepho': [
        ('Sepho', ['Genesis 36:23'], None),
        ('Sepho@Gen36:11', ['Genesis 36:11', 'Genesis 36:15'], None),
    ],
    'Saul': [
        ('Saul', ['Genesis 46:10', 'Exodus 6:15'], None),
        ('Saul@Gen36:37', ['Genesis 36:37'], None),
    ],
    'Ebal': [
        ('Ebal', ['Genesis 36:23'], None),
        ('Ebal@Gen10:28', ['Genesis 10:26-29'], None),
    ],
    'Hiram': [
        ('Hiram@Gen38:1', ['Genesis 38:1'], None),
    ],
    'Hira': [
        ('Hiram@Gen38:1', ['Genesis 38:12'], None),
    ],
    'Sichem': [
        ('Sichem@Gen12:6', ['Genesis 12:6', 'Genesis 35:4', 'Genesis 37:12-14'], None),
        ('Sichem@Gen33:19', ['Genesis 33:19', 'Genesis 34:2-26'], None),
    ],
    'Israel': [
        ('Jacob', ['Genesis 37:3', 'Genesis 37:13', 'Genesis 43:6', 'Genesis 43:11', 'Genesis 45:21', 'Genesis 46:1', 'Genesis 46:8', 'Genesis 47:31', 'Genesis 48:10', 'Genesis 48:13', 'Genesis 49:2'], None),
        ('Israel@Gen32:32', ['Genesis 32:32', 'Genesis 34:7', 'Genesis 36:31', 'Genesis 49:7', 'Genesis 49:16', 'Genesis 49:28'], None),
        ('Israel', ['Genesis 33:20', 'Genesis 47:27', 'Genesis 48:20', 'Genesis 49:24'], None),
    ],
    'Edom': [
        ('Esau', ['Genesis 25:30', 'Genesis 36:1', 'Genesis 36:8', 'Genesis 36:19'], None),
        ('Edom@Gen32:3', ['Genesis 32:3', 'Genesis 36:16-17', 'Genesis 36:21', 'Genesis 36:31'], None),
        ('Edom@Gen36:9', ['Genesis 36:9', 'Genesis 36:43'], None),
    ],
    'Mambre': [
        ('Mambre@Gen14:13', ['Genesis 14:13', 'Genesis 14:24'], None),
    ],
    'Salem': [
        ('Salem', ['Genesis 14:18'], None),
    ],
}


def _cv(ref):
    m = re.search(r"(\d+):(\d+)(?:-(\d+))?$", ref)
    return int(m.group(1)), int(m.group(2)), int(m.group(3) or m.group(2))


def resolver(base, ref):
    """id do nó para o nome-base num versículo de Gênesis (como tools/pessoas.resolver, sem a ordem): não homônimo = o
    próprio nome; homônimo fora das passagens, ou em mais de uma (homônimos repetidos no versículo) = None."""
    if base not in PASSAGENS:
        return base
    c, v, _ = _cv(ref)
    livro = ref.split()[0]
    achados = []
    for i, passagens, _ordem in PASSAGENS[base]:
        for p in passagens:
            pc, ini, fim = _cv(p)
            if p.split()[0] == livro and pc == c and ini <= v <= fim:
                achados.append(i)
                break
    return achados[0] if len(achados) == 1 else None
