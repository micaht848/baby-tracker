// Book and toy picks by the child's age in years (0 is the first year, 5 is 5 and up). Words only, no code.
// "he", "his" and {name} are swapped for the child's own when shown.
// Titles and authors were checked against publisher, library and School Library Journal lists in January 2027.
// Books: [title, author, why]. Toys: [toy, why, what to watch for].
const BOOK_PICKS = {
  0: [
    ['Look, Look!', 'Peter Linenthal', 'Bold black-and-white pictures that are easy for a young baby to see.'],
    ['Global Babies', 'The Global Fund for Children', "Photos of babies from around the world. Babies love looking at faces."],
    ['Ten Little Fingers and Ten Little Toes', 'Mem Fox', 'A rhyme to say while you touch his fingers and toes.'],
    ['Peek-a-Who?', 'Nina Laden', 'Peek-a-boo with a book: a hole in the page hints at who comes next.'],
    ['Moo, Baa, La La La!', 'Sandra Boynton', 'Animal sounds to make back and forth.'],
    ['Goodnight Moon', 'Margaret Wise Brown', 'Slow, soft words for the end of the day.']
  ],
  1: [
    ["Where Is Baby's Belly Button?", 'Karen Katz', 'Flaps to lift and body parts to find.'],
    ['Dear Zoo', 'Rod Campbell', 'An animal behind every flap, and a sound for each one.'],
    ['Brown Bear, Brown Bear, What Do You See?', 'Bill Martin Jr.', 'The same question on every page, so he learns what comes next.'],
    ['Freight Train', 'Donald Crews', 'Colors, a train and very few words.'],
    ['First 100 Words', 'Roger Priddy', 'Photos of everyday things to point at and name.'],
    ['The Going to Bed Book', 'Sandra Boynton', 'Bath, pajamas, teeth, bed. Good for a new bedtime routine.']
  ],
  2: [
    ['Good Night, Gorilla', 'Peggy Rathmann', 'Almost no words, so the two of you tell the story.'],
    ['The Very Hungry Caterpillar', 'Eric Carle', 'Counting, days of the week and holes to poke.'],
    ['Where Is the Green Sheep?', 'Mem Fox', 'Short lines, opposites, and a sheep to look for.'],
    ['Llama Llama Red Pajama', 'Anna Dewdney', 'For a child who calls you back after lights out.'],
    ['The Snowy Day', 'Ezra Jack Keats', 'A quiet walk through the snow. Ask him what he would do.'],
    ['Chicka Chicka Boom Boom', 'Bill Martin Jr. and John Archambault', 'Letters climb a tree to a beat he can clap.']
  ],
  3: [
    ["Don't Let the Pigeon Drive the Bus!", 'Mo Willems', 'The Pigeon begs, and he gets to say no.'],
    ['Press Here', 'Hervé Tullet', 'Press, tilt and shake the book, then turn the page to see what happened.'],
    ['Go Away, Big Green Monster!', 'Ed Emberley', 'He makes the monster appear, then sends it away.'],
    ['Goodnight, Goodnight, Construction Site', 'Sherri Duskey Rinker', 'The trucks finish work and go to sleep, one by one.'],
    ['Bear Snores On', 'Karma Wilson', 'A rhyming story with a line he can say with you.'],
    ['Corduroy', 'Don Freeman', 'A bear looks for his button and finds a friend.']
  ],
  4: [
    ['Where the Wild Things Are', 'Maurice Sendak', 'Max is angry, goes far away and comes home to a hot supper.'],
    ['The Gruffalo', 'Julia Donaldson', 'A small mouse outsmarts everyone. Fun to read in voices.'],
    ['Harold and the Purple Crayon', 'Crockett Johnson', 'Harold draws his own adventure. Get paper ready for after.'],
    ['Click, Clack, Moo: Cows That Type', 'Doreen Cronin', 'The cows want blankets, and they can type.'],
    ['Knuffle Bunny: A Cautionary Tale', 'Mo Willems', 'A toddler loses her bunny and can’t make Dad understand.'],
    ['The Day the Crayons Quit', 'Drew Daywalt', 'Every crayon has a complaint. Ask which one is right.']
  ],
  5: [
    ['Frog and Toad Are Friends', 'Arnold Lobel', 'Short chapters for a child who is starting to read.'],
    ['We Are in a Book!', 'Mo Willems', 'Two voices, one for each of you.'],
    ['Last Stop on Market Street', 'Matt de la Peña', 'A bus ride with a lot of why questions.'],
    ['A Sick Day for Amos McGee', 'Philip C. Stead', 'Zoo animals look after the man who looks after them.'],
    ['Locomotive', 'Brian Floca', 'A long train trip with real detail on how it all works.'],
    ['Harold and the Purple Crayon', 'Crockett Johnson', 'Read it, then draw the next page together.']
  ]
};
const TOY_PICKS = {
  0: [
    ['Rattle or ring to hold', 'Light enough to grab and shake.', 'In one piece, and bigger than his mouth.'],
    ['Baby-safe mirror', 'He will study faces, his own included.', 'Unbreakable plastic, never glass.'],
    ['Soft ball with bumps', 'Easy to grab, and it rolls just out of reach.', 'Too big to fit in his mouth.'],
    ['Teething ring', 'Everything goes in his mouth now. Give him something made for it.', 'In one piece, with nothing that can come off.'],
    ['Cloth or board book', 'He can hold it, chew it and look at it.', 'No ribbons, strings or loose stitching.'],
    ['Floor mat for tummy time', 'A place to push up and reach for a toy.', 'For the floor while he is awake. Mobiles and hanging toys come off the crib by 5 months.']
  ],
  1: [
    ['Big blocks', 'Stack two, knock them down, do it again.', '2 to 4 inches wide, with no paint coming off.'],
    ['Bucket and things to drop in', 'Filling and emptying is the whole game.', 'Use things bigger than his mouth.'],
    ['Push toy', 'Something steady to walk behind.', 'Keep it away from stairs.'],
    ['Toy phone', 'He copies the way you talk.', 'Check that the battery cover has a screw.'],
    ['Soft doll or stuffed animal', 'He can hug it, feed it and put it to bed.', 'Stitched eyes and nose, no buttons or ribbons.'],
    ['Washable crayons', 'Big paper and big scribbles.', 'Nontoxic, and sit with him. He will taste them.']
  ],
  2: [
    ['Wooden puzzle with big pieces', 'Turning a piece until it fits is hard work at 2.', 'Every piece bigger than his mouth.'],
    ['Big snap-together blocks', 'Towers, trucks and houses.', 'Get the large size made for under 3.'],
    ['Ball to kick', 'Kicking and chasing burn energy before dinner.', 'Bigger than 1.75 inches across. Smaller balls can block his throat.'],
    ['Toy food and plates', 'He cooks, you eat. Good for new words.', 'No small pieces that look good enough to eat.'],
    ['Ride-on toy', 'Pushing with his feet builds balance.', 'Inside or in a fenced yard, away from stairs, pools and cars.'],
    ['Dress-up hats and bags', 'He gets to be you for a while.', 'No long strings, scarves or beads.']
  ],
  3: [
    ['Puzzle with more pieces', 'Start with the corners together.', 'Small pieces are not for brothers or sisters under 3.'],
    ['Building set', 'He can make what he sees in his head.', 'Small pieces are not for brothers or sisters under 3.'],
    ['Tricycle', 'Pedaling takes legs and planning at once.', 'Helmet on every time, and you within reach.'],
    ['Dress-up clothes', 'He can be a doctor, a cook or a dog.', 'Nothing that ties around his neck.'],
    ['Play dough', 'Rolling and pinching build strong hands.', 'Most store-bought dough has wheat in it. Check if he has an allergy.'],
    ['Paint and big brushes', 'Cover the table and let him go.', 'Look for a nontoxic label.']
  ],
  4: [
    ['First board game', 'Taking turns, and losing now and then.', 'Count the small pieces back into the box.'],
    ['Train set or cars and road', 'He plans the route, you follow.', 'Check for small wheels that come loose.'],
    ['Puppets', 'A puppet can say what is hard to say.', 'No loose eyes or buttons.'],
    ['Safety scissors and paper', 'Snip first, then cut on a line.', 'Blunt tips, at the table, with you there.'],
    ['Wagon', 'He can haul rocks, toys and a stuffed bear.', 'No riding near a street or down a hill.'],
    ['Matching cards', 'Find two that go together.', 'Keep the cards dry and the pieces off the floor if you have a baby.']
  ],
  5: [
    ['Building set with plans', 'Following steps, then making his own.', 'Small pieces are not for brothers or sisters under 3.'],
    ['Train set', 'Lay out the track, test it, change it.', 'Skip sets with strong magnets that can come loose.'],
    ['Card game for two', 'Waiting, counting and being a good sport.', 'Put the box away when a baby is around.'],
    ['Scooter or bike', 'Something the two of you can do outside.', 'Helmet on every time, away from traffic.'],
    ['50-piece puzzle', 'Leave it out and add a few pieces a day.', 'Small pieces are not for brothers or sisters under 3.'],
    ['Drawing kit', 'Markers, tape and a stack of paper.', 'Look for a nontoxic label.']
  ]
};
// Extra picks that match what a parent saved under conditions. from/to are ages in years.
const SHELF_NEEDS = [
  { find:/speech|language|few words|talk/i, label:'For a child with few words', from:1, to:5,
    books:[['First 100 Words', 'Roger Priddy', 'He can point and you say the word.'], ['Good Night, Gorilla', 'Peggy Rathmann', 'Almost no words to keep up with. Any sound he makes counts.'], ['Knuffle Bunny: A Cautionary Tale', 'Mo Willems', 'A toddler who can’t make Dad understand. He may know the feeling.']],
    toys:[['Picture cards', 'Hold up two so he can point to the one he wants.', 'Thick cards without rings or clips.'], ['Bubbles', 'Wait with the wand closed until he looks, points or makes a sound.', 'You hold the bottle.'], ['Toy food and plates', 'Lots of chances for "more", "hot" and "all done".', 'No small pieces that look good enough to eat.']] },
  { find:/autis|sensory|asd\b/i, label:'Calm and predictable', from:4, to:99,
    books:[['A Friend for Henry', 'Jenn Bailey', 'Henry is on the autism spectrum and looks for a friend at school.'], ['The Color Monster', 'Anna Llenas', 'Feelings sorted by color, one at a time.'], ['Steam Train, Dream Train', 'Sherri Duskey Rinker', 'A bedtime train loaded car by car, with a steady rhyme.']],
    toys:[['Train set', 'Track to lay out his own way, with no noise.', 'Skip sets with strong magnets that can come loose.'], ['Sand timer', 'He can see 5 minutes running out before a change.', 'Plastic, not glass.'], ['Putty or a squeeze toy', 'Something quiet for his hands in the car or at the store.', 'Throw it out if it splits.']] }
];
