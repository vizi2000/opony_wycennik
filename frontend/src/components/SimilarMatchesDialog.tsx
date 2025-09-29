import { Fragment } from 'react';
import { Dialog, Transition } from '@headlessui/react';

interface SimilarTire {
  ean: string;
  brand: string;
  model: string;
  size: string;
  similarityScore: number;
  differences: string[];
}

interface SimilarMatchesDialogProps {
  open: boolean;
  onClose: () => void;
  items: SimilarTire[];
}

const SimilarMatchesDialog = ({ open, onClose, items }: SimilarMatchesDialogProps) => {
  return (
    <Transition.Root show={open} as={Fragment}>
      <Dialog as="div" className="relative z-10" onClose={onClose}>
        <Transition.Child
          as={Fragment}
          enter="ease-out duration-200"
          enterFrom="opacity-0"
          enterTo="opacity-100"
          leave="ease-in duration-150"
          leaveFrom="opacity-100"
          leaveTo="opacity-0"
        >
          <div className="fixed inset-0 bg-gray-900/40" />
        </Transition.Child>

        <div className="fixed inset-0 z-10 overflow-y-auto">
          <div className="flex min-h-full items-end justify-center p-4 text-center sm:items-center sm:p-6">
            <Transition.Child
              as={Fragment}
              enter="ease-out duration-200"
              enterFrom="opacity-0 translate-y-4 sm:translate-y-0 sm:scale-95"
              enterTo="opacity-100 translate-y-0 sm:scale-100"
              leave="ease-in duration-150"
              leaveFrom="opacity-100 translate-y-0 sm:scale-100"
              leaveTo="opacity-0 translate-y-4 sm:translate-y-0 sm:scale-95"
            >
              <Dialog.Panel className="relative transform overflow-hidden rounded-xl bg-white px-6 pb-6 pt-5 text-left shadow-xl transition-all sm:w-full sm:max-w-3xl">
                <div className="flex items-start justify-between">
                  <div>
                    <Dialog.Title className="text-lg font-semibold text-gray-900">
                      Podobne oferty konkurencji
                    </Dialog.Title>
                    <p className="mt-1 text-sm text-gray-500">
                      Porównaj parametry i zdecyduj, czy chcesz użyć jednej z propozycji.
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={onClose}
                    className="rounded-full p-2 text-gray-400 hover:text-gray-700"
                  >
                    <span className="sr-only">Zamknij</span>
                    ×
                  </button>
                </div>

                <div className="mt-5 space-y-4">
                  {items.length === 0 && (
                    <p className="text-sm text-gray-500">Brak podobnych ofert dla bieżących wyników.</p>
                  )}

                  {items.map(item => (
                    <div key={`${item.ean}-${item.similarityScore}`} className="rounded-lg border border-gray-200 p-4">
                      <div className="flex flex-wrap items-center justify-between gap-4">
                        <div>
                          <div className="text-sm font-medium text-gray-900">
                            {item.brand} {item.model}
                          </div>
                          <div className="text-xs text-gray-500">{item.size}</div>
                          {item.differences?.length > 0 && (
                            <ul className="mt-2 list-inside list-disc text-xs text-gray-500">
                              {item.differences.map(diff => (
                                <li key={diff}>{diff}</li>
                              ))}
                            </ul>
                          )}
                        </div>
                        <div className="text-right">
                          <div className="text-xs uppercase text-gray-400">Podobieństwo</div>
                          <div className="text-2xl font-semibold text-brand-primary">{item.similarityScore}%</div>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                <div className="mt-6 flex justify-end gap-2 border-t border-gray-100 pt-4">
                  <button onClick={onClose} className="px-4 py-2 text-sm text-gray-600 hover:text-gray-800">
                    Zamknij
                  </button>
                </div>
              </Dialog.Panel>
            </Transition.Child>
          </div>
        </div>
      </Dialog>
    </Transition.Root>
  );
};

export default SimilarMatchesDialog;
