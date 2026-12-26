from Common import utils


class Competitor:
    def __init__(self, id, registrationId, name, country, prSingle, prAverage, records, event, preparedFact):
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
        self.factUpdated = False
        self.bpa = None
        self.wpa = None
        self.recordFact = ''
        self.rankingFact = ''
        self.preparedFact = preparedFact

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

    def getFact(self):
        if self.recordFact == '' and self.rankingFact == '':
            return self.preparedFact
        elif self.recordFact == '':
            return self.rankingFact
        elif self.rankingFact == '':
            return self.recordFact
        else:
            return '\n'.join([self.rankingFact, self.recordFact])

    def updateRecordFact(self):
        oldRecordFact = self.recordFact
        if len(self.results) != utils.SOLVE_COUNT[utils.EVENTS[self.event]] - 1:
            self.recordFact = ''
        elif self.bpa is None or self.bpa.tag == '' or self.bpa.tag == self.wpa.tag:
            self.recordFact = ''
        else:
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
        if self.recordFact != oldRecordFact:
            self.factUpdated = True

    def updateRankingFact(self, bestPotential4):
        # We're only interested in 3 type of facts:
        # - If someone can secure a win against everyone else's BPA
        # - If someone can secure a podium against everyone else's BPA
        # - If the top 3 have already finished, can't get beaten by anyone else's BPA (except maybe current competitor), and the current competitor has a BPA that can podium.
        #    In this case, we want to be precise on potential spots.
        oldRankingFact = self.rankingFact
        if bestPotential4[2].bpa is None or self.bpa.result > bestPotential4[2].bpa.result:  # Enough to check these cases
            self.rankingFact = ''

        else:
            if self in bestPotential4:
                podium = [competitor for competitor in bestPotential4 if competitor is not self]
            else:
                podium = bestPotential4[0:3]

            targets = []

            podiumFinished = all(competitor.resultFinal for competitor in podium)
            # Podium is finished: precise results
            if podiumFinished:
                if self.bpa.result <= podium[0].currentResult and self.wpa.result >= podium[0].currentResult:
                    targets.append((utils.resultToString(utils.getTargetWithSingle(
                        self.results, podium[0].currentResult, podium[0].bestResult, self.event)), "1st place"))
                if self.bpa.result <= podium[1].currentResult and self.wpa.result >= podium[1].currentResult:
                    targets.append((utils.resultToString(utils.getTargetWithSingle(
                        self.results, podium[1].currentResult, podium[1].bestResult, self.event)), "2nd place"))
                if self.bpa.result <= podium[2].currentResult and self.wpa.result >= podium[2].currentResult:
                    targets.append((utils.resultToString(utils.getTargetWithSingle(
                        self.results, podium[2].currentResult, podium[2].bestResult, self.event)), "3rd place"))
            # Podium isn't finished: securing
            elif utils.CRITERIA[utils.EVENTS[self.event]] == 'average':
                # Securing the win
                if self.bpa.result <= podium[0].bpa.result and self.wpa.result >= podium[0].bpa.result:
                    # Remove extra case with tied averages and a single already better
                    if podium[0].resultFinal and not (self.wpa.result == podium[0].currentResult and self.bestResult <= podium[0].bestResult):
                        targets.append((utils.resultToString(utils.getTargetWithSingle(
                            self.results, podium[0].currentResult, podium[0].bestResult, self.event)), "1st place"))
                    else:
                        target = utils.getTargetWithSingle(self.results, podium[0].bpa.result, 0, self.event)
                        if target != 0:
                            targets.append((utils.resultToString(target), "securing the win"))
                # 2nd place: only interesting if it's final (not securing)
                if self.bpa.result <= podium[1].bpa.result and self.wpa.result >= podium[1].bpa.result:
                    if podium[1].resultFinal and \
                        not (self.wpa.result == podium[1].currentResult and self.bestResult <= podium[1].bestResult) and \
                        (podium[0].wpa.result, podium[0].bestResult) < (podium[1].currentResult, podium[1].bestResult) and \
                        ((podium[2].resultFinal and (podium[2].currentResult, podium[2].bestResult) >= (podium[1].currentResult, podium[1].bestResult)) or
                         (not podium[2].resultFinal and podium[2].bpa.result > podium[1].currentResult)):
                        targets.append((utils.resultToString(utils.getTargetWithSingle(
                            self.results, podium[1].currentResult, podium[1].bestResult, self.event)), "2nd place"))
                # Securing the podium/3rd place
                if self.bpa.result <= podium[2].bpa.result and self.wpa.result >= podium[2].bpa.result:
                    if podium[2].resultFinal and \
                        not (self.wpa.result == podium[2].currentResult and self.bestResult <= podium[2].bestResult) and \
                        (podium[0].wpa.result, podium[0].bestResult) < (podium[2].currentResult, podium[2].bestResult) and \
                            (podium[1].wpa.result, podium[1].bestResult) < (podium[2].currentResult, podium[2].bestResult):
                        targets.append((utils.resultToString(utils.getTargetWithSingle(
                            self.results, podium[2].currentResult, podium[2].bestResult, self.event)), "3rd place"))
                    else:
                        target = utils.getTargetWithSingle(self.results, podium[2].bpa.result, 0, self.event)
                        if target != 0:
                            targets.append((utils.resultToString(target), "securing the podium"))

            if len(targets) == 0:
                self.rankingFact = ''
            else:
                self.rankingFact = 'Needs ' + ', '.join([f'{result} for {record}' for (result, record) in targets])
        if oldRankingFact != self.rankingFact:
            self.factUpdated = True
