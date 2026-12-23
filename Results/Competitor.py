from Common import utils


class Competitor:
    def __init__(self, id, registrationId, name, country, prAverage, records, event):
        self.id = id
        self.registrationId = registrationId
        self.name = name
        self.country = country
        self.recordsAverage = utils.getRecordsAverage(records, country, event, prAverage)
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
            'bpa': self.bpa.toDictBPAWPA() if self.bpa is not None else None,
            'wpa': self.wpa.toDictBPAWPA() if self.wpa is not None else None
        }
        return dictCompetitor

    def updateRecordFact(self):
        if self.bpa is None or self.bpa.tag == '' or self.bpa.tag == self.wpa.tag:
            self.recordFact = ''
            return

        targets = []
        if self.bpa.tag in ['WR'] and self.wpa.tag not in ['WR']:
            targets.append((utils.resultToString(utils.getSimpleTarget(self.results, self.recordsAverage['WR'])), 'WR'))
        if self.bpa.tag in ['CR', 'WR'] and self.wpa.tag not in ['CR', 'WR']:
            targets.append((utils.resultToString(utils.getSimpleTarget(self.results, self.recordsAverage['CR'])), 'CR'))
        if self.bpa.tag in ['NR', 'CR', 'WR'] and self.wpa.tag not in ['NR', 'CR', 'WR']:
            targets.append((utils.resultToString(utils.getSimpleTarget(self.results, self.recordsAverage['NR'])), 'NR'))
        if self.bpa.tag in ['PR', 'NR', 'CR', 'WR'] and self.wpa.tag not in ['PR', 'NR', 'CR', 'WR']:
            targets.append((utils.resultToString(utils.getSimpleTarget(self.results, self.recordsAverage['PR'])), 'PR'))

        self.recordFact = 'Needs ' + ', '.join([f'{result} for {record}' for (result, record) in targets])
