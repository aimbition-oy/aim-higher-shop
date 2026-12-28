Feature: Preferred way to pay

  Rule: A customer can choose, change and remove one preferred way to pay, which is invoice, card or MobilePay

    @S-1
    Scenario: Anna chooses invoice
      Given Anna has no way to pay saved
      When Anna chooses invoice
      Then Anna's data shows invoice as her way to pay

    @S-1
    Scenario: Anna changes her mind
      Given Anna has chosen invoice
      When Anna chooses MobilePay
      Then Anna's data shows MobilePay as her way to pay

    @S-1
    Scenario: Anna removes her choice
      Given Anna has chosen invoice
      When Anna removes her choice
      Then Anna's data shows that nothing is chosen

    @S-1
    Scenario: There is nothing to remove
      Given Anna has no way to pay saved
      When Anna removes her choice
      Then Anna gets the same answer as when there was a choice to remove
      And Anna's data shows that nothing is chosen

  Rule: Anything other than invoice, card or MobilePay is refused, and what was saved before stays

    @S-1
    Scenario: A card number is sent
      Given Anna has chosen invoice
      When Anna sends "4111 1111 1111 1111" as her way to pay
      Then it is refused
      And Anna's data shows invoice as her way to pay
      And "4111 1111 1111 1111" is kept nowhere, not even in the log

    @S-1
    Scenario: The choice is empty
      Given Anna has chosen invoice
      When Anna sends an empty choice
      Then it is refused
      And Anna's data shows invoice as her way to pay

  Rule: Only the customer sees their way to pay, and it is part of the data they can ask for

    @S-1
    Scenario: Anna's choice is part of her data
      Given Anna has ordered a coat for 84.90
      And Anna has chosen card
      When Anna asks for her data
      Then Anna gets her name, her email, her address and 1 order
      And Anna's data shows card as her way to pay

    @S-1
    Scenario: The warehouse prints the label
      Given Anna has ordered a coat for 84.90
      And Anna has chosen MobilePay
      When the warehouse prints the label
      Then the label shows "Anna Virtanen" and "Kotikatu 1, Oulu"
      And the label does not show MobilePay

    @S-1
    Scenario: Ben asks for his own data
      Given Anna has chosen card
      And Ben has chosen nothing
      When Ben asks for his data
      Then Ben sees that nothing is chosen
      And Ben learns nothing about Anna's choice of card

    # The upgrade in the test environment also compares data saved by the version before.
    @S-1 @already-true
    Scenario: Anna was a customer before the update
      Given Anna gave her address and ordered a coat before the update
      When Anna asks for her data
      Then Anna gets her name, her email, her address and 1 order
      And Anna sees that nothing is chosen

  Rule: The log may say that a choice was saved or removed, but not which one and not whose

    @S-1
    Scenario: The log of a choice
      Given Anna has no way to pay saved
      When Anna chooses MobilePay
      And Anna removes her choice
      Then the log says that a choice was saved and removed
      And the log does not say MobilePay
      And the log does not say that it was Anna

  Rule: The way to pay and the delivery address are independent, and the address and ordering work as they do today

    @S-1
    Scenario: Ben has given no address
      Given Ben hasn't given his details
      When Ben chooses MobilePay
      Then the choice is saved
      And Ben's data shows MobilePay as his way to pay

    @S-1
    Scenario: Anna removes her choice and keeps her address
      Given Anna has given her details
      And Anna has chosen invoice
      When Anna removes her choice
      Then Anna's address is still "Kotikatu 1, Oulu"

    @S-1
    Scenario: Anna moves
      Given Anna has chosen card
      When Anna changes her delivery address to "Rantakatu 5, Oulu"
      Then Anna's address is now "Rantakatu 5, Oulu"
      And Anna's data shows card as her way to pay

    @S-1 @already-true
    Scenario: Anna orders without a choice
      Given Anna has given her details
      And Anna has no way to pay saved
      When Anna orders a coat for 84.90
      Then Anna's order is placed
      And the parcel is addressed to "Kotikatu 1, Oulu"
