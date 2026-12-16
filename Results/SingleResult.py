
from Common import utils


class SingleResult:
    def __init__(self, result: int, tag: str, best: bool = False, worst: bool = False):
        self.result = result
        self.tag = tag
        self.best = best
        self.worst = worst

    def toDictBPAWPA(self):
        dictResult = {
            'result': utils.resultToString(self.result),
            'tag': self.tag
        }
        return dictResult

    def toDict(self):
        dictResult = {
            'result': utils.resultToString(self.result),
            'tag': self.tag,
            'best': self.best,
            'worst': self.worst
        }
        return dictResult
