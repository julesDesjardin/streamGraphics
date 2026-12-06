import copy
import threading
from dataclasses import dataclass, field
import requests

from Common import utils, WCIFParse


@dataclass
class SingleResult:
    result: int
    tag: str
    best: bool | None = None
    worst: bool | None = None


@dataclass
class Competitor:
    id: int
    registrationId: int
    name: str
    country: str
    prSingle: int
    prAverage: int
    results: list[SingleResult] = field(default_factory=list)
    bestResult: int = utils.DNF_RESULT
    currentResult: int = utils.DNF_RESULT
    resultUpdated: bool = False
    bpa: SingleResult | None = None
    wpa: SingleResult | None = None


class Results:
    def __init__(self, wcif, records, compId, datastream, venues, rooms, event, round, group, focusedCompetitor, reloadPeriod, numberRanked, numberFocused):
        self.wcif = wcif
        self.records = records
        self.compId = compId
        self.datastream = datastream
        self.venues = venues
        self.rooms = rooms
        self.event = event
        self.round = round
        self.group = group
        self.focusedCompetitor = focusedCompetitor
        self.reloadPeriod = reloadPeriod
        self.numberRanked = numberRanked
        self.numberFocused = numberFocused

        # Get competitor's seeds for ranking later + get competitors' id in the wcif (not registrant id)
        competitorsRanked = WCIFParse.getAllCompetitorsRanked(wcif, event)
        competitorsRank = {}
        competitorsId = {}
        for (i, competitor) in enumerate(competitorsRanked):
            competitorsRank[WCIFParse.getRegistrantId(wcif, competitor)] = i + 1
            competitorsId[WCIFParse.getRegistrantId(wcif, competitor)] = competitor

        # Get all competitors: first get their registrationId
        self.requestUrl = f"v1/competitions/{self.compId}/live/rounds/{f'{utils.EVENTS[self.event]}-r{self.round}'}"
        requestCompetitors = utils.getRequestResult(self.requestUrl)['competitors']
        self.allCompetitors = []
        for competitor in requestCompetitors:
            if competitor['registrant_id'] not in competitorsId:
                continue
            self.allCompetitors.append(Competitor(
                id=competitor['registrant_id'], registrationId=competitor['id'], name=utils.cleanName(competitor['name']), country=competitor['country_iso2'],
                prSingle=WCIFParse.getPb(wcif, competitorsId[competitor['registrant_id']], event, 'single'),
                prAverage=WCIFParse.getPb(wcif, competitorsId[competitor['registrant_id']], event, 'average')
            ))

        self.allCompetitors.sort(key=lambda x: competitorsRank[x.id])
        self.anyResultUpdated = False

        # Get competitors in the group
        self.competitorsInGroup = []
        for (venue, room) in zip(venues, rooms):
            for competitor in WCIFParse.getCompetitors(wcif, venue, room, event, round, group):
                self.competitorsInGroup.append(WCIFParse.getRegistrantId(wcif, competitor[0]))

        self.sendLock = threading.Lock()
        self.stopEvent = threading.Event()
        self.sendPayloads()  # Send initial TimeTower
        self.resultsThread = threading.Thread(target=self.fullLoop, daemon=True)
        self.resultsThread.start()

    def updateResults(self):
        workingCopy = copy.deepcopy(self.allCompetitors)

        for competitor in workingCopy:
            competitor.resultUpdated = False
        self.anyResultUpdated = False

        try:
            data = utils.getRequestResult(self.requestUrl)
            competitorsFromId = {c.registrationId: c for c in workingCopy}
            for result in data['results']:
                competitor = competitorsFromId.get(result['registration_id'])
                if competitor is not None:
                    for (i, attempt) in enumerate(result['attempts']):
                        if i >= len(competitor.results):
                            competitor.results.append(SingleResult(result=utils.filterDNFAttempt(attempt['value']),
                                                                   tag=WCIFParse.getTag(self.wcif, self.records, competitor.id, attempt['value'], self.event, 'single')))
                            competitor.resultUpdated = True
                            self.anyResultUpdated = True
                        elif competitor.results[i].result != utils.filterDNFAttempt(attempt['value']):
                            competitor.results[i] = SingleResult(result=utils.filterDNFAttempt(attempt['value']),
                                                                 tag=WCIFParse.getTag(self.wcif, self.records, competitor.id, attempt['value'], self.event, 'single'))
                            competitor.resultUpdated = True
                            self.anyResultUpdated = True
        except Exception as e:
            print(f"Error fetching results: {e}")

        # TODO handle best, worst, currentResult + tags

        if self.anyResultUpdated:
            for competitor in workingCopy:
                if competitor.resultUpdated:
                    competitor.currentResult = utils.getCurrentResult(competitor.results, utils.CRITERIA[utils.EVENTS[self.event]])
                    competitor.bestResult = min(r.result for r in competitor.results)

            workingCopy.sort(key=lambda competitor: (competitor.currentResult, competitor.bestResult))

        self.allCompetitors = workingCopy

    def sendPayloads(self):
        with self.sendLock:
            if self.stopEvent.is_set():
                return
            payload = {}
            # TimeTower
            payload['TimeTower'] = self.allCompetitors[0:self.numberRanked]

            # GroupResults
            competitors = []
            for competitor in self.allCompetitors:
                if competitor.id in self.competitorsInGroup:
                    competitors.append(competitor)
            payload['GroupResults'] = competitors[0:self.numberFocused]

            # CardResults
            for competitor in self.allCompetitors:
                if competitor.id == self.focusedCompetitor:
                    if competitor.resultUpdated:
                        payload['CardResults'] = competitor
                    break

            utils.sendPayload(self.datastream, payload)

    def fullLoop(self):
        while (not self.stopEvent.is_set()):
            self.updateResults()
            if self.anyResultUpdated:
                self.sendPayloads()
            self.stopEvent.wait(self.reloadPeriod / 1000)
