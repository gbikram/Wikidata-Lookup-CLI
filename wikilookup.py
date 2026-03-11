#!/usr/bin/env python3

import argparse
import requests
import json

SPARQL_ENDPOINT = "https://query.wikidata.org/sparql"

QUERY_TEMPLATE = """
SELECT DISTINCT
  ?inputEntity ?inputEntityLabel
  ?pivot ?pivotLabel
  ?alias
  ?website
  ?subsidiary ?subsidiaryLabel ?subsidiaryWebsite
WHERE {

  SERVICE wikibase:mwapi {
      bd:serviceParam wikibase:api "EntitySearch".
      bd:serviceParam wikibase:endpoint "www.wikidata.org".
      bd:serviceParam mwapi:search "%s".
      bd:serviceParam mwapi:language "en".
      ?inputEntity wikibase:apiOutputItem mwapi:item.
  }

  ?inputEntity wdt:P31/wdt:P279* wd:Q43229 .

  OPTIONAL { ?inputEntity wdt:P749 ?parent . }

  BIND(COALESCE(?parent, ?inputEntity) AS ?pivot)

  OPTIONAL {
      ?pivot skos:altLabel ?alias .
      FILTER (LANG(?alias)="en")
  }

  OPTIONAL { ?pivot wdt:P856 ?website }

  OPTIONAL {
      ?subsidiary wdt:P749 ?pivot .
      OPTIONAL { ?subsidiary wdt:P856 ?subsidiaryWebsite }
  }

  SERVICE wikibase:label { bd:serviceParam wikibase:language "en". }
}
LIMIT 200
"""


def query_wikidata(keyword):

    query = QUERY_TEMPLATE % keyword

    headers = {
        "Accept": "application/sparql-results+json",
        "User-Agent": "company-alias-cli/1.0"
    }

    response = requests.get(
        SPARQL_ENDPOINT,
        params={"query": query, "format": "json"},
        headers=headers,
        timeout=30
    )

    response.raise_for_status()

    return response.json()


def normalize_results(data):

    results = []

    for row in data["results"]["bindings"]:

        results.append({
            "entity": row.get("pivotLabel", {}).get("value"),
            "alias": row.get("alias", {}).get("value"),
            "domain": row.get("website", {}).get("value"),
            "subsidiary": row.get("subsidiaryLabel", {}).get("value"),
            "subsidiary_domain": row.get("subsidiaryWebsite", {}).get("value")
        })

    return results


def main():

    parser = argparse.ArgumentParser(
        description="Lookup company aliases and subsidiaries via Wikidata"
    )

    parser.add_argument(
        "keyword",
        help="Company name, alias, or subsidiary (e.g. 'hpe', 'aruba networks')"
    )

    args = parser.parse_args()

    data = query_wikidata(args.keyword)
    results = normalize_results(data)

    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
