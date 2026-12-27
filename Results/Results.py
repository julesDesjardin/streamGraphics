import copy
import threading
from dataclasses import dataclass, field
import requests

from Common import utils, WCIFParse
from Results import SingleResult, Competitor
import traceback


class Results:
    def __init__(self, wcif, records, compId, datastream, venues, rooms, event, round, group, focusedCompetitor, reloadPeriod, numberRanked, numberFocused, customFacts):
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
        self.customFacts = customFacts

        # Get competitor's seeds for ranking later + get competitors' id in the wcif (not registrant id)
        competitorsRanked = WCIFParse.getAllCompetitorsRanked(wcif, event)
        competitorsRank = {}
        competitorsId = {}
        for (i, competitor) in enumerate(competitorsRanked):
            competitorsRank[WCIFParse.getRegistrantId(wcif, competitor)] = i + 1
            competitorsId[WCIFParse.getRegistrantId(wcif, competitor)] = competitor

        # Competitors come from the live API: one attempt here, and the worker loop keeps trying if it fails
        self.requestUrl = f"v1/competitions/{self.compId}/live/rounds/{f'{utils.EVENTS[self.event]}-r{self.round}'}"
        self.competitorsRank = competitorsRank
        self.competitorsId = competitorsId
        self.allCompetitors = []
        self.competitorsLoaded = False
        self.loadCompetitors()
        self.anyResultUpdated = False

        # Get competitors in the group
        self.competitorsInGroup = []
        for (venue, room) in zip(venues, rooms):
            for competitor in WCIFParse.getCompetitors(wcif, venue, room, event, round, group):
                self.competitorsInGroup.append(competitor[0])

        self.cardPending = False
        self.factPending = False
        self.sendLock = threading.Lock()
        self.stopEvent = threading.Event()
        if self.competitorsLoaded:
            self.sendPayloads()  # Send initial TimeTower
        self.resultsThread = threading.Thread(target=self.fullLoop, daemon=True)
        self.resultsThread.start()

    def loadCompetitors(self):
        data = utils.getRequestResult(self.requestUrl)
        if data is None:
            return False
        competitors = []
        for competitor in data['competitors']:
            if competitor['registrant_id'] not in self.competitorsId:
                continue
            wcifId = self.competitorsId[competitor['registrant_id']]
            competitors.append(Competitor.Competitor(
                id=wcifId, registrationId=competitor['id'], name=utils.cleanName(competitor['name']), country=competitor['country_iso2'],
                prSingle=WCIFParse.getPb(self.wcif, wcifId, self.event, 'single'),
                prAverage=WCIFParse.getPb(self.wcif, wcifId, self.event, 'average'),
                records=self.records, event=self.event,
                preparedFact=self.customFacts[utils.EVENTS[self.event]].get(WCIFParse.getWCAID(self.wcif, wcifId), '')))
        competitors.sort(key=lambda x: self.competitorsRank[WCIFParse.getRegistrantId(self.wcif, x.id)])
        self.allCompetitors = competitors
        self.competitorsLoaded = True
        return True

    def updateResults(self):
        if not self.competitorsLoaded:
            # The API was down when this Results was created: keep trying until the competitors are known
            self.anyResultUpdated = self.loadCompetitors()  # True triggers the initial TimeTower send
            return
        workingCopy = copy.deepcopy(self.allCompetitors)

        for competitor in workingCopy:
            competitor.resultUpdated = False
            competitor.factUpdated = False
        self.anyResultUpdated = False

        try:
            data = utils.getRequestResult(self.requestUrl)
            competitorsFromId = {c.registrationId: c for c in workingCopy}
            for result in data['results']:
                competitor = competitorsFromId.get(result['registration_id'])
                if competitor is not None:
                    for (i, attempt) in enumerate(result['attempts']):
                        if i >= len(competitor.results):
                            competitor.results.append(SingleResult.SingleResult(result=utils.filterDNFAttempt(attempt['value']),
                                                                                tag=WCIFParse.getTag(self.wcif, self.records, competitor.id, attempt['value'], self.event, 'single')))
                            competitor.resultUpdated = True
                            self.anyResultUpdated = True
                        elif competitor.results[i].result != utils.filterDNFAttempt(attempt['value']):
                            competitor.results[i] = SingleResult.SingleResult(result=utils.filterDNFAttempt(attempt['value']),
                                                                              tag=WCIFParse.getTag(self.wcif, self.records, competitor.id, attempt['value'], self.event, 'single'))
                            competitor.resultUpdated = True
                            self.anyResultUpdated = True
                    if len(competitor.results) > len(result['attempts']):  # Remove attempts that were removed
                        del competitor.results[len(result['attempts']):]
        except Exception as e:
            print(f"Error fetching results: {e}")
            traceback.print_exc()

        if self.anyResultUpdated:
            for competitor in workingCopy:
                if competitor.resultUpdated:
                    competitor.currentResult = utils.getCurrentResult([r.result for r in competitor.results], utils.CRITERIA[utils.EVENTS[self.event]])

                    if len(competitor.results) == utils.SOLVE_COUNT[utils.EVENTS[self.event]]:
                        competitor.resultFinal = True
                    else:
                        competitor.resultFinal = False

                    if len(competitor.results) >= 2 and utils.CRITERIA[utils.EVENTS[self.event]] == 'average':
                        bestResult = min(r.result for r in competitor.results)
                        worstResult = max(r.result for r in competitor.results)
                        competitor.bestResult = bestResult
                        bestFound = False
                        worstFound = False
                        for result in competitor.results:
                            if result.result == bestResult and not bestFound:
                                result.best = True
                                bestFound = True
                            else:
                                result.best = False
                                # Nesting the 2 loops to avoid marking the same result as both best and worst in case of ties
                                if result.result == worstResult and not worstFound:
                                    result.worst = True
                                    worstFound = True
                                else:
                                    result.worst = False

                    bpa = utils.getBPA([r.result for r in competitor.results], competitor.prSingle, self.event)
                    if bpa is not None:
                        competitor.bpa = SingleResult.SingleResult(result=bpa,
                                                                   tag=WCIFParse.getTag(self.wcif, self.records, competitor.id, bpa, self.event, 'average'))
                    else:
                        competitor.bpa = None
                    wpa = utils.getWPA([r.result for r in competitor.results], self.event)
                    if wpa is not None:
                        competitor.wpa = SingleResult.SingleResult(result=wpa,
                                                                   tag=WCIFParse.getTag(self.wcif, self.records, competitor.id, wpa, self.event, 'average'))
                    else:
                        competitor.wpa = None

                    competitor.updateRecordFact()

            workingCopy.sort(key=lambda competitor: (competitor.currentResult, competitor.bestResult))

            if utils.CRITERIA[utils.EVENTS[self.event]] != 'single' and len(workingCopy) > 3:
                bestPotential4 = sorted(workingCopy, key=lambda competitor: (
                    competitor.bpa.result if competitor.bpa is not None else 0,
                    competitor.resultFinal))[0:4]

                for competitor in workingCopy:
                    if len(competitor.results) == utils.SOLVE_COUNT[utils.EVENTS[self.event]] - 1:
                        competitor.updateRankingFact(bestPotential4)
                    else:
                        if competitor.rankingFact != '':
                            competitor.rankingFact = ''
                            competitor.factUpdated = True

        self.allCompetitors = workingCopy

    def sendPayloads(self):
        with self.sendLock:
            if self.stopEvent.is_set():
                return True
            payload = {}

            if self.numberRanked > 0:
                payload['TimeTower'] = utils.getTimeTowerPayload(self.allCompetitors, self.numberRanked, self.event)
            if self.numberFocused > 0:
                payload['GroupResults'] = utils.getGroupResultsPayload(self.allCompetitors, self.competitorsInGroup, self.numberFocused, self.event)

            # CardResults
            for index, competitor in enumerate(self.allCompetitors):
                if competitor.id == self.focusedCompetitor:
                    if competitor.resultUpdated or self.cardPending:
                        payload['CardResults'] = competitor.toFullDict(index + 1)
                    if competitor.factUpdated or self.factPending:
                        payload['Fact'] = competitor.getFact()
                    break
            try:
                utils.sendPayload(self.datastream, payload)
            except requests.RequestException as e:
                print(f"Error sending payload: {e}")
                self.cardPending = self.cardPending or 'CardResults' in payload
                self.factPending = self.factPending or 'Fact' in payload
                return False
            self.cardPending = False
            self.factPending = False
            return True

    def fullLoop(self):
        sendPending = False
        while not self.stopEvent.is_set():
            try:
                self.updateResults()
                sendPending = sendPending or self.anyResultUpdated
                if sendPending:
                    sendPending = not self.sendPayloads()
            except Exception:
                traceback.print_exc()
            self.stopEvent.wait(self.reloadPeriod / 1000)
