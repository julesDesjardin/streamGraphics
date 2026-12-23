from Common import utils


class Competitor:
    def __init__(self, id, registrationId, name, country, prSingle, prAverage, records, event):
        self.id = id
        self.registrationId = registrationId
        self.name = name
        self.country = country
        self.prSingle = prSingle
        self.recordsAverage = utils.getRecordsAverage(records, country, event, prAverage)
        self.event = event
        self.results = []
        self.bestResult = utils.DNF_RESULT
        self.currentResult = utils.DNF_RESULT
        self.resultFinal = False
        self.resultUpdated = False
        self.bpa = None
        self.wpa = None
        self.recordFact = ''

    def toTimeTowerDict(self, rank, event):
        dictCompetitor = {
            'rank': rank,
            'name': self.name,
            'country': self.country,
            'solveCount': f'{len(self.results)}/{utils.SOLVE_COUNT[utils.EVENTS[event]]}',
            'resultFinal': self.resultFinal,
            'currentResult': utils.resultToString(self.currentResult)
        }
        return dictCompetitor

    def toFullDict(self, rank):
        dictCompetitor = {
            'rank': rank,
            'name': self.name,
            'country': self.country,
            'results': [result.toDict() for result in self.results],
            'bpa': self.bpa.toDictBPAWPA() if len(self.results) == 4 else None,
            'wpa': self.wpa.toDictBPAWPA() if len(self.results) == 4 else None
        }
        return dictCompetitor

    def updateRecordFact(self):
        if len(self.results) != utils.SOLVE_COUNT[utils.EVENTS[self.event]] - 1:
            self.recordFact = ''
            return
        if self.bpa is None or self.bpa.tag == '' or self.bpa.tag == self.wpa.tag:
            self.recordFact = ''
            return

        targets = []
        if self.bpa.tag in ['WR'] and self.wpa.tag not in ['WR'] and self.recordsAverage['WR'] is not None:
            targets.append((utils.resultToString(utils.getTarget(self.results, self.recordsAverage['WR'], self.event)), 'WR'))
        if self.bpa.tag in ['CR', 'WR'] and self.wpa.tag not in ['CR', 'WR'] and self.recordsAverage['CR'] is not None:
            targets.append((utils.resultToString(utils.getTarget(self.results, self.recordsAverage['CR'], self.event)), 'CR'))
        if self.bpa.tag in ['NR', 'CR', 'WR'] and self.wpa.tag not in ['NR', 'CR', 'WR'] and self.recordsAverage['NR'] is not None:
            targets.append((utils.resultToString(utils.getTarget(self.results, self.recordsAverage['NR'], self.event)), 'NR'))
        if self.bpa.tag in ['PR', 'NR', 'CR', 'WR'] and self.wpa.tag not in ['PR', 'NR', 'CR', 'WR'] and self.recordsAverage['PR'] is not None:
            targets.append((utils.resultToString(utils.getTarget(self.results, self.recordsAverage['PR'], self.event)), 'PR'))

        if len(targets) == 0:
            self.recordFact = ''
        else:
            self.recordFact = 'Needs ' + ', '.join([f'{result} for {record}' for (result, record) in targets])
