User guide
==========

Roles
-----

=============  ===============================================================
Role           What they can do
=============  ===============================================================
Reader         View articles and newsletters, subscribe to publishers and
               journalists, see a personal feed, receive emails.
Journalist     Create, view, update and delete their own articles and
               newsletters.
Editor         Review, update, delete and approve any article; update and
               delete newsletters.
=============  ===============================================================

Each role is a Django group with matching permissions
(see :mod:`news.roles`).

Approving an article
--------------------

1. A journalist submits an article. It starts as *pending*.
2. An editor opens the **Review queue** and clicks **Approve**
   (or calls ``POST /api/articles/<id>/approve/``).
3. The approval signal (:mod:`news.signals`) then:

   * emails every subscribed reader (:func:`news.services.email_subscribers`),
   * posts the article to ``/api/approved/``
     (:func:`news.services.post_approved_article`).

REST API
--------

Get a token, then send it with every request::

    POST /api/token/   {"username": "...", "password": "..."}
    Authorization: Token <your token>

=======  ================================  ==========================
Method   Endpoint                          Who
=======  ================================  ==========================
GET      /api/articles/                    Everyone (approved only)
GET      /api/articles/subscribed/         Readers
GET      /api/articles/<id>/               Everyone
POST     /api/articles/                    Journalists
PUT      /api/articles/<id>/               Editors, or the author
DELETE   /api/articles/<id>/               Editors, or the author
POST     /api/articles/<id>/approve/       Editors
GET      /api/newsletters/                 Everyone
GET      /api/publishers/                  Everyone
=======  ================================  ==========================
