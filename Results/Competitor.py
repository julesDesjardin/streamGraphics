from Common import utils


class Competitor:
    def __init__(self, id, registrationId, name, country, prSingle, prAverage):
        self.id = id
        self.registrationId = registrationId
        self.name = name
        self.country = country
        self.prSingle = prSingle
        self.prAverage = prAverage
        self.results = []
        self.bestResult = utils.DNF_RESULT
        self.currentResult = utils.DNF_RESULT
        self.resultFinal = False
        self.resultUpdated = False
        self.bpa = None
        self.wpa = None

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
