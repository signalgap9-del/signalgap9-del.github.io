---
title: "Die deutsche Industrie hat zehn Jahre lang standardisiert, wie Maschinen sich beschreiben. Agenten sollten aufmerksam werden."
description: "Ein praxisnaher Leitfaden zur Asset Administration Shell (Verwaltungsschale, AAS) für Ingenieure, die industrielle KI-Agenten bauen: was die IDTA-Spezifikation tatsächlich festlegt, wie man Anlagendaten mit dem Eclipse BaSyx Python SDK modelliert und bereitstellt, und warum standardisierte Teilmodelle mit semantischen IDs die richtige Werkzeugoberfläche für LLM-Agenten in der Fertigung sind."
pubDate: "2026-12-24"
kind: "field-guide"
evidence:
  - "Die Codebeispiele in diesem Artikel wurden mit dem veröffentlichten basyx-python-sdk-Paket (MIT-Lizenz) ausgeführt; die gezeigten Ausgaben sind reale Programmausgaben, keine Paraphrase."
  - "Die Aussagen zur Spezifikation stammen aus der IDTA-AAS-Spezifikationsreihe (Teile 1, 2, 3a, 5), siehe Referenzen."
topics:
  - "Asset Administration Shell"
  - "Verwaltungsschale"
  - "Industrielle KI-Agenten"
  - "Digitaler Zwilling"
  - "Industrie 4.0"
  - "Eclipse BaSyx"
  - "Model Context Protocol"
  - "Semantische Interoperabilität"
abstract: "Erklärt die Asset Administration Shell, das von der deutschen Industrie vorangetriebene standardisierte Informationsmodell für digitale Zwillinge, als konkrete Infrastruktur für industrielle KI-Agenten. Behandelt das Metamodell, semantische IDs, das BaSyx Python SDK mit ausgeführten Beispielen und die Abbildung von AAS-Repositories auf Agenten-Werkzeugoberflächen wie MCP. Benennt ehrlich, wo der Standard greift und wo nicht."
limitations:
  - "Der Autor steht am Anfang seiner industriellen Deployment-Erfahrung mit AAS; das Integrationsargument ist aus Spezifikation und SDK abgeleitet, nicht aus einem Produktivrollout."
  - "Die AAS-Verbreitung konzentriert sich auf die deutsche und europäische Fertigungsindustrie; Belege für die Nutzung speziell bei Halbleiter-Fertigungsanlagen sind bislang dünn."
  - "Die MCP-Abbildung ist architektonische Argumentation, keine ausgelieferte Integration."
references:
  - title: "IDTA — AAS Specifications (Parts 1-5)"
    url: "https://industrialdigitaltwin.org/en/content-hub/aasspecifications"
  - title: "Eclipse BaSyx Python SDK"
    url: "https://github.com/eclipse-basyx/basyx-python-sdk"
  - title: "BaSyx Python SDK documentation"
    url: "https://basyx-python-sdk.readthedocs.io"
  - title: "IDTA — AAS Submodel Templates"
    url: "https://industrialdigitaltwin.org/en/content-hub/submodels"
  - title: "SmartFactory-KL — aas-mcp: MCP server for Asset Administration Shells"
    url: "https://github.com/SmartFactory-KL/aas-mcp"
  - title: "Plattform Industrie 4.0"
    url: "https://www.plattform-i40.de/IP/Navigation/EN/Home/home.html"
---

**Inhalt** [1. Die Frage, mit der alles beginnt](#question) [2. Was die Asset Administration Shell tatsächlich ist](#what) [3. Praxis: Anlagen modellieren mit BaSyx](#handson) [4. Warum dies die Werkzeugoberfläche ist, die Agenten brauchen](#agents) [5. Reichweite des Standards und die Rolle der Regulierung](#reach) [6. Was ich damit vorhabe](#doing)

## 1. Die Frage, mit der alles beginnt

Jeder nützliche Software-Agent beantwortet eine Frage gut: Woran wird er angeschlossen? Ein Coding-Agent hängt an einem Compiler, einer Testsuite, einem Repository. Die Schnittstelle ist maschinell prüfbar, und die gesamte agentische Welle reitet auf dieser Tatsache.

Nun dieselbe Frage für einen Agenten, der an Produktionsanlagen arbeiten soll: Woran schließt man ihn an?

Die ehrliche Antwort in den meisten Fabriken von heute ist ein Chaos. Eine Siemens-SPS, die OPC-UA-Tags exponiert, benannt von wem auch immer die Linie 2011 in Betrieb genommen hat. Ein SECS/GEM-Datenstrom aus Halbleiteranlagen, voll mit kryptischen Variablen-IDs. Herstellerspezifische Steuerungssoftware von FANUC oder Mitsubishi. Proprietäre MES-Exporte. Historian-Tabellen, deren Spaltennamen Abkürzungen von Abkürzungen sind. Die Information existiert, aber jede Maschine spricht ihren eigenen Dialekt, und nichts sagt einem, was ein Wert *bedeutet*.

Ich baue Agenten für den Betrieb von Halbleiter-Fertigungsanlagen, diese Frage ist für mich also nicht akademisch. Und je tiefer ich gegraben habe, desto öfter stieß ich auf eine Antwort, die die europäische Industrie, insbesondere Deutschland, seit einem Jahrzehnt leise vorantreibt: die Asset Administration Shell, kurz AAS, auf Deutsch *Verwaltungsschale*. Dieser Artikel ist ein Praxisleitfaden für Ingenieure, die Agenten bauen, geschrieben aus der Spezifikation heraus und mit dem echten Werkzeug in der Hand.

## 2. Was die Asset Administration Shell tatsächlich ist

Legt man die Industrie-4.0-Mythologie beiseite, ist die AAS eine konkrete, nüchterne, nützliche Sache: **ein standardisiertes Informationsmodell für alles Wissenswerte über ein Asset, plus eine standardisierte REST-API zu dessen Bereitstellung.**

Die Struktur in einem Durchgang:

- **Asset**: das Ding selbst. Eine Pumpe, eine CNC-Maschine, eine Nassprozess-Reinigungsanlage, eine ganze Linie.
- **Asset Administration Shell (Verwaltungsschale)**: die digitale Repräsentation dieses Assets, adressierbar über einen global eindeutigen Identifikator.
- **Teilmodelle (Submodels)**: der Inhalt der Schale, organisiert in modularen Einheiten. Ein Teilmodell enthält das Typenschild. Ein anderes die technische Dokumentation. Ein weiteres die Betriebsparameter. Ein weiteres den CO₂-Fußabdruck. Jedes Teilmodell ist selbst ein adressierbares Objekt.
- **Submodellelemente**: innerhalb eines Teilmodells die eigentlichen Eigenschaften, Dateien, Operationen und Referenzen, angeordnet in einem typisierten Baum.

Zwei Designentscheidungen machen daraus mehr als ein weiteres XML-Schema.

**Erstens: Alles hat einen global eindeutigen, auflösbaren Identifikator.** Shells, Teilmodelle, sogar einzelne Konzeptbeschreibungen tragen URIs. Registries (Teil des Standards) ermöglichen das Nachschlagen, welcher Server die Schale zu einem gegebenen Asset hält. Discovery-Dienste finden sie. Das ist die DNS-artige Schicht, die Fabrikdaten nie hatten.

**Zweitens: semantische IDs.** Jedes Element in einem Teilmodell kann eine `semanticId` tragen, eine Referenz auf ein extern definiertes Konzept, standardisiert in Datenspezifikationen wie IEC 61360 oder Katalogen wie ECLASS. Die Eigenschaft heißt lokal `ChamberPressure`, aber ihre semantische ID zeigt auf ein global definiertes Konzept: was Druck bedeutet, in welcher Einheit, mit welcher Genauigkeitsklasse. Zwei Maschinen zweier Hersteller, modelliert von zwei verschiedenen Integratoren, werden vergleichbar, weil beide auf dasselbe semantische Konzept zeigen. Das ist der Unterschied zwischen Daten und Bedeutung, und es ist das Stück, das für Agenten am meisten zählt, wie Abschnitt 4 zeigt.

Die Spezifikationsfamilie, herausgegeben von der IDTA (Industrial Digital Twin Association, Frankfurt), ist modular:

| Teil | Inhalt |
| --- | --- |
| Teil 1 (01001) | Das Metamodell selbst |
| Teil 2 (01002) | Die HTTP/REST-API: Repositories, Registries, Discovery |
| Teil 3a (01003-a) | Datenspezifikation IEC 61360: wie Konzepte semantisch definiert werden |
| Teil 3b (01003-b) | Maßeinheiten als Datenspezifikation |
| Teil 4 (01004) | Security |
| Teil 5 (01005) | AASX, das Paketdateiformat für den Austausch von Shells |

Teil 3b nur am Rande: Maßeinheiten sind ein erstklassiger, standardisierter Bestandteil des Modells. Wer je eine Pipeline debuggt hat, die mTorr, Torr und Pascal mischte, versteht, warum das zählt.

## 3. Praxis: Anlagen modellieren mit BaSyx

Die referenzielle Open-Source-Implementierung ist Eclipse BaSyx, gepflegt maßgeblich von Fraunhofer IESE und Industriebeitragenden. Das Python SDK installiert sich aus PyPI:

```bash
pip install basyx-python-sdk
```

Hier das kleinste sinnvolle Beispiel: die Modellierung einer betrieblichen Eigenschaft einer Nassprozess-Reinigungsanlage. Echter Code, den ich gegen das veröffentlichte Paket ausgeführt habe:

```python
from basyx.aas import model

# Eine semantische Referenz: was diese Eigenschaft *bedeutet*, global definiert
semantic_ref = model.ExternalReference(
    (model.Key(
        type_=model.KeyTypes.GLOBAL_REFERENCE,
        value='https://example.org/Properties/ChamberPressure'
    ),)
)

prop = model.Property(
    id_short='ChamberPressure',
    value_type=model.datatypes.Double,
    value=170.0,
    semantic_id=semantic_ref
)

submodel = model.Submodel('https://example.org/submodels/wet-bench-07/opdata')
submodel.submodel_element.add(prop)
```

Serialisierung nach JSON:

```python
from basyx.aas.adapter.json import write_aas_json_file

data: model.DictIdentifiableStore[model.Identifiable] = model.DictIdentifiableStore()
data.add(submodel)
write_aas_json_file(file='submodel.json', data=data)
```

Die reale Ausgabe, unbearbeitet:

```json
{"submodels": [{"modelType": "Submodel",
  "id": "https://example.org/submodels/wet-bench-07/opdata",
  "submodelElements": [{
    "idShort": "ChamberPressure",
    "modelType": "Property",
    "semanticId": {"type": "ExternalReference", "keys": [
      {"type": "GlobalReference",
       "value": "https://example.org/Properties/ChamberPressure"}]},
    "value": "170.0",
    "valueType": "xs:double"}]}]}
```

Ein Detail dieser Ausgabe verdient Aufmerksamkeit, weil es in der Praxis zwickt: Der Wert ist der *String* `"170.0"`, die Typinformation steckt in `valueType`. Ein Agent (und jeder andere Consumer) muss anhand von `valueType` casten, statt JSON-Typen zu vertrauen. Kleinigkeit, echtes Integrationsdetail, genau die Sorte, die man nur lernt, wenn man den Code laufen lässt.

Über das Objektmodell hinaus liefert das SDK drei operativ wichtige Dinge:

- **Einen Server** (Docker-Image), der die Teil-2-REST-API implementiert: AAS-Repository, Submodel-Repository, Registry, Discovery. Man modelliert in Python, stellt über Standard-HTTP bereit, und jeder konforme Client kann konsumieren.
- **Ein Compliance-Tool**, das prüft, ob eine JSON/XML/AASX-Datei dem offiziellen Schema entspricht. Validierung ist maschinell prüfbar, also CI-fähig.
- **Serialisierer** für JSON, XML und das AASX-Paketformat.

Und entscheidend: Man modelliert selten bei null. Die IDTA veröffentlicht **standardisierte Teilmodell-Templates** (Typenschild, technische Daten, Dokumentation, CO₂-Fußabdruck und mehr), damit ein Typenschild überall ein Typenschild ist, mit vereinbarten Semantiken.

## 4. Warum dies die Werkzeugoberfläche ist, die Agenten brauchen

Zurück zur Agentenfrage. Woran sollte ein industrieller Agent angeschlossen werden? Was die AAS einem LLM-Agenten gibt, das rohe OPC-UA-Tags oder SECS/GEM-Ströme nicht geben:

**Grounding.** Das härteste Problem für einen Agenten, der Anlagendaten liest, ist nicht der Zugriff, sondern die Bedeutung. Ein Tag namens `PRS_CH1_ACT` sagt einem Modell nichts Verlässliches. Eine Eigenschaft, deren semantische ID auf eine standardisierte Konzeptdefinition zeigt, sagt ihm exakt, welche physikalische Größe dies ist, in welcher Einheit, definiert von einem Standardisierungsgremium. Die semantische ID ist die Brücke von Tokenmanipulation zu physischer Realität. Wenn ein Agent über Kammerdruck nachdenkt, will ich, dass er über ein Konzept nachdenkt, auf das sich die Industrie geeinigt hat, statt aus einem Spaltennamen zu raten.

**Eine typisierte, auffindbare Oberfläche.** Teilmodelle sind modular, typisiert und template-beschränkt. Ein Agent steht nicht vor einem flachen Sumpf von zehntausend Tags; er navigiert einen strukturierten Baum, in dem das Typenschild hier liegt, die technische Dokumentation dort, die Betriebsparameter in diesem Teilmodell, jedes nach veröffentlichten Templates. Discovery ist Teil des Standards: Finde die Schale zu diesem Asset, zähle ihre Teilmodelle auf, löse Referenzen auf.

**Maschinell prüfbare Validierung.** Das Compliance-Tool bedeutet: Jedes Artefakt, das ein Agent erzeugt (ein verändertes Teilmodell, eine aktualisierte Dokumentreferenz), kann deterministisch gegen das Schema validiert werden, bevor irgendetwas Nachgelagertes es konsumiert. Ich habe an anderer Stelle geschrieben, warum industrielle Agenten maschinell prüfbare Verifikation dringender brauchen als größere Modelle; ein standardisiertes, schema-validiertes Datenmodell ist genau das Substrat, das solche Verifikation billig macht.

**Eine natürliche MCP-Abbildung.** Das Model Context Protocol braucht Ressourcen und Werkzeuge mit stabilen, wohlbeschriebenen Schnittstellen. Ein AAS-Repository bildet sich sauber darauf ab: Shells und Teilmodelle sind adressierbare Ressourcen mit Standard-REST-Semantik, und Submodel-Operationen sind aufrufbare Aktionen mit definierten Eingaben. Ich bin nicht der Einzige, der das sieht: SmartFactory KL hat bereits einen experimentellen MCP-Server für AAS-Zugriff über BaSyx veröffentlicht. Die Schnittmenge ist jung, was anders formuliert heißt: Die Leute, die beide Seiten verstehen, sind gerade rar.

## 5. Reichweite des Standards und die Rolle der Regulierung

Vermessene Behauptungen, weil dieses Feld Hype anzieht:

Die AAS ist für Lebenszyklus- und Interoperabilitätsdaten entworfen: Typenschilder, Dokumentation, Fähigkeiten, Parameter, digitale Produktpässe. Sie ist ein Informationsmodell und eine API, damit Wertschöpfungsketten maschinenlesbare Asset-Daten über Firmengrenzen hinweg austauschen können. Millisekunden-Regelkreise bleiben auf Feldbussen und Echtzeitprotokollen; die AAS liegt darüber als semantische Schicht.

Die heutige Verbreitung konzentriert sich dort, wo der Standard geboren wurde: deutscher und europäischer Maschinenbau, Automotive, Automatisierung. Catena-X, der Datenraum der Automobilzulieferkette, baut darauf. Belege für die Nutzung speziell bei Halbleiter-Fertigungsanlagen sind bislang dünn; die Halbleiterwelt läuft weiterhin auf SECS/GEM und den GEM300-Standards für die Equipment-Kommunikation, und die Überbrückung dieser Welten ist echte Ingenieursarbeit, keine Folie.

Aber es gibt eine treibende Kraft, die man kennen sollte: Regulierung. Die Anforderungen der EU an den digitalen Produktpass (der Batteriepass kommt zuerst, weitere Produktkategorien folgen im Rahmen der Ökodesign-Verordnung) verlangen exakt die Art standardisierter, maschinenlesbarer, firmenübergreifender Produktdaten, für die die AAS entworfen wurde. Die DPP4.0-Arbeit der IDTA ist die direkte Antwort. Standards, die Regulierung voranzieht, hören auf, optional zu sein, und die Zulieferer, die die europäische Industrie bedienen, werden das zuerst spüren.

## 6. Was ich damit vorhabe

Drei Dinge, unverstellt formuliert.

Erstens lerne ich den Standard in die Tiefe und trage zum BaSyx-Ökosystem bei, weil die Schnittstelle von Agenten-Infrastruktur und standardisierten industriellen Datenmodellen der Ort ist, an dem ich arbeiten will, und die Leute, die diese Schnittstelle in Europa pflegen, um genau diese Projekte konzentriert sind.

Zweitens nutze ich die AAS als Referenzdesign in meiner eigenen Equipment-Ontologie-Arbeit für den Betrieb von Halbleiterfertigung: wie man Teilmodelle für Anlagenzustände strukturiert, wie man semantische Konzepte sauber bindet, wie man das Modell dünn genug hält, um es zu verifizieren.

Drittens schreibe ich darüber auf Englisch, weil das meiste tiefe AAS-Material entweder auf Deutsch oder in Spezifikationssprache ist, und die Agenten-Infrastruktur-Community der englischsprachigen KI-Welt kaum bemerkt hat, dass dieser Standard existiert. (Dieser Artikel ist die deutschsprachige Fassung; das englische Original liegt unter [writing/asset-administration-shell-agents.html](/writing/asset-administration-shell-agents.html).) Wer auf beiden Seiten dieser Schnittstelle arbeitet, findet mich leicht.

Die Maschinen haben bereits gelernt, sich in einer Standardsprache zu beschreiben. Die Agenten sollten lesen lernen, was sie sagen.
