"""Threading utilities for MeiteiAnnotator."""
#----------------------- Threading utilities -----------------------#
#                                                                   #
#   WorkerThread(task: Callable, *args, **kwargs)                   #
#          run()                                                    #
#          get_result()                                             #
#          get_exception()                                          #
#-------------------------------------------------------------------#

from PyQt6.QtCore import QThread, pyqtSignal


class WorkerThread(QThread):
    """Base worker thread for background tasks."""

    finished = pyqtSignal()
    error = pyqtSignal(Exception)
    progress = pyqtSignal(int)

    def __init__(self, task, *args, **kwargs):
        """
        Initialize worker thread.

        Args:
            task: Callable to run in thread
            *args: Positional arguments for task
            **kwargs: Keyword arguments for task
        """
        super().__init__()
        self.task = task
        self.args = args
        self.kwargs = kwargs
        self._result = None
        self._exception = None

    def run(self):
        """Execute the task."""
        try:
            self._result = self.task(*self.args, **self.kwargs)
            self.finished.emit()
        except Exception as e:
            self._exception = e
            self.error.emit(e)

    def get_result(self):
        """Get the result of the task execution."""
        return self._result

    def get_exception(self):
        """Get the exception if task failed."""
        return self._exception

